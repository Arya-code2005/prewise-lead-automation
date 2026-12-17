from dataclasses import dataclass
from enum import StrEnum
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.capture.normalization import clean_email, clean_handle, clean_phone
from app.domain.enums import LeadSource
from app.domain.models import NormalizedLead
from app.repositories.lead_repository import SqlAlchemyLeadRepository
from app.repositories.models import LeadIdentity, LeadRecord, WebhookEvent
from app.repositories.supporting import AuditLogRepository, ErrorQueueRepository


class ResolutionOutcome(StrEnum):
    NEW_LEAD = "NEW_LEAD"
    EXISTING_LEAD = "EXISTING_LEAD"
    DUPLICATE_EVENT = "DUPLICATE_EVENT"
    IDENTITY_CONFLICT = "IDENTITY_CONFLICT"


@dataclass
class ResolutionResult:
    outcome: ResolutionOutcome
    lead_id: UUID | None
    event_id: UUID


class IdentityResolutionService:
    """Caller owns the transaction. No delivery or downstream processing occurs here."""

    def __init__(self, session: Session):
        self.session = session

    def resolve_event(self, event_id: UUID) -> ResolutionResult:
        for attempt in range(2):
            event = self.session.get(WebhookEvent, str(event_id))
            if event is None:
                raise LookupError(f"Captured event not found: {event_id}")
            if event.lead_id:
                return ResolutionResult(
                    ResolutionOutcome.DUPLICATE_EVENT, UUID(event.lead_id), event_id
                )
            if event.processing_status == "IDENTITY_CONFLICT":
                return ResolutionResult(ResolutionOutcome.IDENTITY_CONFLICT, None, event_id)
            from app.capture.service import CaptureService
            from app.repositories.supporting import WebhookEventRepository

            normalized = CaptureService(WebhookEventRepository(self.session)).normalize_event(
                event_id
            )
            try:
                return self.resolve(normalized, event)
            except IntegrityError as exc:
                if not self._identity_unique_conflict(exc) or attempt == 1:
                    raise
                self.session.rollback()
                # Retry once in a fresh transaction, re-reading event and identities.
        raise RuntimeError("Identity resolution retry exhausted")

    def resolve(self, lead: NormalizedLead, event: WebhookEvent) -> ResolutionResult:
        if event.lead_id:
            return ResolutionResult(
                ResolutionOutcome.DUPLICATE_EVENT, UUID(event.lead_id), UUID(event.id)
            )
        identity_values = self._identities(lead)
        matched: set[str] = set()
        for kind, namespace, value in identity_values:
            row = self.session.scalar(
                select(LeadIdentity).where(
                    LeadIdentity.identity_type == kind,
                    LeadIdentity.namespace == namespace,
                    LeadIdentity.normalized_value == value,
                )
            )
            if row:
                matched.add(row.lead_id)
        if len(matched) > 1:
            event.processing_status = "IDENTITY_CONFLICT"
            event.error_details = "HUMAN_REVIEW_REQUIRED: identity keys map to multiple CRM leads"
            ErrorQueueRepository(self.session).add(
                "HUMAN_REVIEW",
                "identity_conflict",
                "Captured identities resolve to multiple CRM leads; manual reconciliation required",
                event_id=UUID(event.id),
                recovery_metadata={
                    "workflow_stage": "identity_resolution",
                    "reason": "identity_conflict",
                },
                failure_status="HUMAN_REVIEW",
            )
            payload = event.payload_json or {}
            AuditLogRepository(self.session).add(
                "identity_conflict",
                correlation_ref=event.id,
                masked_input={
                    "source": event.source,
                    "event_id": event.id,
                    "inquiry": payload.get("message"),
                    "email": payload.get("email"),
                    "phone": payload.get("phone"),
                    "name": payload.get("name") or payload.get("sender_name"),
                },
                decision="HUMAN_REVIEW_REQUIRED",
                metadata={"workflow_stage": "identity_resolution", "reason": "identity_conflict"},
            )
            self.session.flush()
            return ResolutionResult(ResolutionOutcome.IDENTITY_CONFLICT, None, UUID(event.id))
        repo = SqlAlchemyLeadRepository(self.session)
        if matched:
            lead_id = next(iter(matched))
            self._add_missing_contact(self.session.get(LeadRecord, lead_id), lead)
            outcome = ResolutionOutcome.EXISTING_LEAD
        else:
            repo.create(lead)
            lead_id = str(lead.lead_id)
            outcome = ResolutionOutcome.NEW_LEAD
        try:
            for kind, namespace, value in identity_values:
                exists = self.session.scalar(
                    select(LeadIdentity.id).where(
                        LeadIdentity.identity_type == kind,
                        LeadIdentity.namespace == namespace,
                        LeadIdentity.normalized_value == value,
                    )
                )
                if not exists:
                    self.session.add(
                        LeadIdentity(
                            lead_id=lead_id,
                            identity_type=kind,
                            namespace=namespace,
                            normalized_value=value,
                        )
                    )
            event.lead_id = lead_id
            event.processing_status = "IDENTITY_RESOLVED"
            repo.record_activity(
                UUID(lead_id),
                {
                    "activity_type": "CAPTURED",
                    "description": "Inbound inquiry captured",
                    "actor": "system",
                    "metadata": {"event_id": event.id, "source": event.source},
                },
            )
            self.session.flush()
        except IntegrityError:
            raise
        return ResolutionResult(outcome, UUID(lead_id), UUID(event.id))

    @staticmethod
    def _identities(lead: NormalizedLead) -> list[tuple[str, str, str]]:
        result = []
        if lead.contact.email:
            result.append(("email", "global", clean_email(lead.contact.email)))
        phone = clean_phone(lead.contact.phone)
        if phone and phone.startswith("+"):
            result.append(("phone", "global", phone))
        if lead.source == LeadSource.INSTAGRAM:
            handle = clean_handle(lead.contact.instagram_handle)
            if handle:
                result.append(("instagram_handle", "INSTAGRAM", handle))
        sender_id = lead.metadata.get("sender_id")
        if lead.source == LeadSource.INSTAGRAM and sender_id:
            result.append(("sender_id", "INSTAGRAM", str(sender_id)))
        return result

    @staticmethod
    def _add_missing_contact(row: LeadRecord, incoming: NormalizedLead) -> None:
        if row is None:
            return
        for field in ("name", "email", "phone", "instagram_handle"):
            if getattr(row, field) is None and getattr(incoming.contact, field):
                setattr(row, field, getattr(incoming.contact, field))

    @staticmethod
    def _identity_unique_conflict(exc: IntegrityError) -> bool:
        message = str(exc.orig).casefold()
        return (
            "lead_identities.identity_type" in message or "uq_identity_namespace_value" in message
        )
