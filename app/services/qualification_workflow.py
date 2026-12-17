"""Transactional orchestration for qualification and clarifications."""

import os
from dataclasses import dataclass
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.orm import Session, sessionmaker

from app.capture.resolution import IdentityResolutionService, ResolutionOutcome
from app.capture.service import CaptureService
from app.domain.enums import LeadStatus, SensitiveCategory
from app.domain.models import NormalizedLead, Qualification
from app.repositories.database import session_scope
from app.repositories.lead_repository import SqlAlchemyLeadRepository
from app.repositories.models import LeadRecord, WebhookEvent
from app.repositories.supporting import AuditLogRepository, WebhookEventRepository
from app.services.lead_transition import LeadTransitionService
from app.services.qualification_extraction import ExtractionResult, QualificationExtractionService
from app.services.qualification_policy import (
    QualificationCompleteness,
    check_completeness,
    detect_safety_issue,
    questions_for_missing_fields,
)


@dataclass(frozen=True)
class QualificationWorkflowResult:
    event_id: UUID | None
    lead_id: UUID | None
    outcome: str
    status: str | None = None
    qualification: Qualification | None = None
    missing_critical_fields: tuple[str, ...] = ()
    questions: tuple[str, ...] = ()
    human_review_required: bool = False
    duplicate: bool = False


class QualificationWorkflowService:
    """Coordinates short DB transactions around an out-of-transaction LLM call."""

    _terminal_event_states = {
        "QUALIFICATION_IN_PROGRESS",
        "QUALIFICATION_COMPLETE",
        "QUALIFICATION_EXHAUSTED",
        "AWAITING_CLARIFICATION",
        "QUALIFICATION_FAILED",
        "HUMAN_REVIEW_REQUIRED",
        "OPTED_OUT",
        "QUALIFICATION_SKIPPED_PROTECTED",
        "QUALIFICATION_BLOCKED",
        "CLARIFICATION_NO_RESPONSE",
        "IDENTITY_CONFLICT",
    }

    def __init__(
        self,
        session_factory: sessionmaker[Session],
        extraction_service: QualificationExtractionService,
        max_clarification_rounds: int | None = None,
    ):
        self.session_factory = session_factory
        self.extraction = extraction_service
        configured_limit = int(os.getenv("QUALIFICATION_MAX_CLARIFICATION_ROUNDS", "2"))
        self.max_clarification_rounds = max(
            0, configured_limit if max_clarification_rounds is None else max_clarification_rounds
        )

    def process_event(self, event_id: UUID) -> QualificationWorkflowResult:
        """Resolve and claim an event, run extraction, then recheck and persist."""
        with session_scope(self.session_factory) as session:
            event = session.get(WebhookEvent, str(event_id))
            if event is None:
                raise LookupError(f"Captured event not found: {event_id}")
            if event.processing_status in self._terminal_event_states:
                return self._result_from_event(event, duplicate=True)

            resolution = IdentityResolutionService(session).resolve_event(event_id)
            if resolution.outcome == ResolutionOutcome.IDENTITY_CONFLICT:
                return QualificationWorkflowResult(
                    event_id, None, "IDENTITY_CONFLICT", human_review_required=True
                )
            event = session.get(WebhookEvent, str(event_id))
            lead_id = resolution.lead_id or (
                UUID(event.lead_id) if event and event.lead_id else None
            )
            if event is None or lead_id is None:
                return QualificationWorkflowResult(event_id, lead_id, "LEAD_UNRESOLVED")

            session.flush()
            claim_source_status = event.processing_status
            claimed = session.execute(
                update(WebhookEvent)
                .where(
                    WebhookEvent.id == str(event_id),
                    WebhookEvent.processing_status == claim_source_status,
                )
                .values(processing_status="QUALIFICATION_IN_PROGRESS")
            )
            if claimed.rowcount != 1:
                session.refresh(event)
                return self._result_from_event(event, duplicate=True)
            session.refresh(event)

            lead_row = session.get(LeadRecord, str(lead_id))
            if lead_row is None:
                return QualificationWorkflowResult(event_id, lead_id, "LEAD_NOT_FOUND")
            status = LeadStatus(lead_row.status)
            if lead_row.opted_out or status == LeadStatus.OPTED_OUT:
                event.processing_status = "QUALIFICATION_SKIPPED_PROTECTED"
                return QualificationWorkflowResult(
                    event_id, lead_id, "PROTECTED_STATUS", status.value, duplicate=True
                )

            normalized = CaptureService(WebhookEventRepository(session)).normalize_event(event_id)
            safety = detect_safety_issue(normalized.message)
            if safety is not None:
                if status in {LeadStatus.CLOSED, LeadStatus.HANDED_OVER} and safety != "opt_out":
                    event.processing_status = "QUALIFICATION_SKIPPED_PROTECTED"
                    return QualificationWorkflowResult(
                        event_id, lead_id, "PROTECTED_STATUS", status.value, duplicate=True
                    )
                return self._apply_safety_issue(session, event, lead_row, event_id, lead_id, safety)

            if status in {LeadStatus.CLOSED, LeadStatus.HANDED_OVER}:
                event.processing_status = "QUALIFICATION_SKIPPED_PROTECTED"
                return QualificationWorkflowResult(
                    event_id, lead_id, "PROTECTED_STATUS", status.value, duplicate=True
                )

            if status not in {LeadStatus.NEW, LeadStatus.AWAITING_CLARIFICATION}:
                event.processing_status = "QUALIFICATION_SKIPPED_PROTECTED"
                return QualificationWorkflowResult(
                    event_id, lead_id, "STATUS_NOT_ELIGIBLE", status.value, duplicate=True
                )

            previous = SqlAlchemyLeadRepository(session).get_qualification(lead_id)
            LeadTransitionService(session).transition(
                lead_id, LeadStatus.QUALIFYING, "Qualification started", "qualification_service"
            )
            event.error_details = None

        # The claiming transaction is committed and its Session closed before the provider call.
        extraction_input = normalized
        extraction_result = self.extraction.extract(extraction_input, context=previous)
        return self._apply_extraction_result(
            event_id, lead_id, normalized, previous, extraction_result
        )

    def expire_no_response(self, lead_id: UUID) -> QualificationWorkflowResult:
        """Close an awaiting clarification window without a background scheduler."""
        with session_scope(self.session_factory) as session:
            row = session.get(LeadRecord, str(lead_id))
            if row is None:
                raise LookupError(f"Lead not found: {lead_id}")
            status = LeadStatus(row.status)
            qualification = SqlAlchemyLeadRepository(session).get_qualification(lead_id)
            completeness = check_completeness(qualification or Qualification())
            if status != LeadStatus.AWAITING_CLARIFICATION:
                return QualificationWorkflowResult(
                    None,
                    lead_id,
                    "NO_RESPONSE_NOT_AWAITING",
                    status.value,
                    qualification,
                    tuple(completeness.missing_fields),
                )

            LeadTransitionService(session).transition(
                lead_id,
                LeadStatus.QUALIFYING,
                "Clarification window expired without a response",
                "qualification_service",
            )
            SqlAlchemyLeadRepository(session).record_activity(
                lead_id,
                {
                    "activity_type": "CLARIFICATION_NO_RESPONSE",
                    "description": (
                        "No customer reply was received before the clarification window closed"
                    ),
                    "actor": "qualification_service",
                    "metadata": {"missing_critical_fields": list(completeness.missing_fields)},
                },
            )
            pending = session.scalar(
                select(WebhookEvent)
                .where(
                    WebhookEvent.lead_id == str(lead_id),
                    WebhookEvent.processing_status == "AWAITING_CLARIFICATION",
                )
                .order_by(WebhookEvent.received_at.desc())
            )
            if pending:
                pending.processing_status = "CLARIFICATION_NO_RESPONSE"
            return QualificationWorkflowResult(
                UUID(pending.id) if pending else None,
                lead_id,
                "NO_RESPONSE_CLOSED",
                LeadStatus.QUALIFYING.value,
                qualification,
                tuple(completeness.missing_fields),
            )

    def _apply_extraction_result(
        self,
        event_id: UUID,
        lead_id: UUID,
        normalized: NormalizedLead,
        previous: Qualification | None,
        result: ExtractionResult,
    ) -> QualificationWorkflowResult:
        with session_scope(self.session_factory) as session:
            event = session.get(WebhookEvent, str(event_id))
            row = session.get(LeadRecord, str(lead_id))
            if event is None or row is None:
                return QualificationWorkflowResult(event_id, lead_id, "RESULT_DISCARDED")
            status = LeadStatus(row.status)
            if (
                event.processing_status != "QUALIFICATION_IN_PROGRESS"
                or row.opted_out
                or status in {LeadStatus.OPTED_OUT, LeadStatus.CLOSED, LeadStatus.HANDED_OVER}
                or status != LeadStatus.QUALIFYING
            ):
                event.processing_status = "QUALIFICATION_BLOCKED"
                return QualificationWorkflowResult(
                    event_id,
                    lead_id,
                    "STATUS_CHANGED_DURING_EXTRACTION",
                    status.value,
                    duplicate=True,
                )

            repository = SqlAlchemyLeadRepository(session)
            if not result.success or result.qualification is None:
                LeadTransitionService(session).transition(
                    lead_id,
                    LeadStatus.HANDED_OVER,
                    "Qualification extraction failed; human review required",
                    "qualification_service",
                )
                event.processing_status = "QUALIFICATION_FAILED"
                event.error_details = result.error_code or "extraction_failed"
                repository.record_activity(
                    lead_id,
                    {
                        "activity_type": "QUALIFICATION_FAILED",
                        "description": "Extraction failed; no qualification values were fabricated",
                        "actor": "qualification_service",
                        "metadata": {"error_code": result.error_code or "extraction_failed"},
                    },
                )
                AuditLogRepository(session).add(
                    "qualification",
                    lead_id=lead_id,
                    correlation_ref=str(event_id),
                    decision="EXTRACTION_FAILED_HUMAN_REVIEW",
                    model_identifier=result.model_id,
                    prompt_version=result.prompt_version,
                    latency_ms=result.latency_ms,
                    token_usage=result.token_usage,
                )
                return QualificationWorkflowResult(
                    event_id,
                    lead_id,
                    "EXTRACTION_FAILED",
                    LeadStatus.HANDED_OVER.value,
                    human_review_required=True,
                )

            current_previous = repository.get_qualification(lead_id) or previous
            qualification = merge_qualification(current_previous, result.qualification)
            completeness = check_completeness(qualification)
            qualification = qualification.model_copy(
                update={"missing_critical_fields": list(completeness.missing_fields)}
            )
            repository.save_qualification(lead_id, qualification)
            repository.record_activity(
                lead_id,
                {
                    "activity_type": "QUALIFICATION_PERSISTED",
                    "description": "Validated qualification extracted and persisted",
                    "actor": "qualification_service",
                    "metadata": {
                        "previous_qualification": (
                            current_previous.model_dump(mode="json") if current_previous else None
                        ),
                        "qualification": qualification.model_dump(mode="json"),
                        "model_id": result.model_id,
                        "prompt_version": result.prompt_version,
                        "token_usage": result.token_usage,
                        "latency_ms": result.latency_ms,
                        "event_id": str(event_id),
                    },
                },
            )
            AuditLogRepository(session).add(
                "qualification",
                lead_id=lead_id,
                correlation_ref=str(event_id),
                sanitized_model_output=qualification.model_dump(mode="json"),
                decision="VALIDATED_QUALIFICATION",
                model_identifier=result.model_id,
                prompt_version=result.prompt_version,
                latency_ms=result.latency_ms,
                token_usage=result.token_usage,
            )

            safety = detect_safety_issue(normalized.message, qualification)
            if safety is not None:
                return self._apply_safety_issue(
                    session, event, row, event_id, lead_id, safety, qualification, completeness
                )

            if not completeness.missing_fields:
                event.processing_status = "QUALIFICATION_COMPLETE"
                event.processed_at = datetime.now(timezone.utc)
                return QualificationWorkflowResult(
                    event_id, lead_id, "QUALIFICATION_COMPLETE", status.value, qualification
                )

            activities = repository.get_activity_history(lead_id)
            asked_fields: set[str] = set()
            rounds = 0
            for activity in activities:
                if activity.activity_type == "CLARIFICATION_REQUESTED":
                    rounds += 1
                    asked_fields.update((activity.metadata_json or {}).get("question_fields", []))
            questions = questions_for_missing_fields(completeness.missing_fields, asked_fields)
            if rounds < self.max_clarification_rounds and questions:
                LeadTransitionService(session).transition(
                    lead_id,
                    LeadStatus.AWAITING_CLARIFICATION,
                    "Qualification has missing critical information",
                    "qualification_service",
                )
                question_texts = tuple(question.text for question in questions[:2])
                event.processing_status = "AWAITING_CLARIFICATION"
                event.processed_at = datetime.now(timezone.utc)
                repository.record_activity(
                    lead_id,
                    {
                        "activity_type": "CLARIFICATION_REQUESTED",
                        "description": "Prepared clarification questions for later delivery",
                        "actor": "qualification_service",
                        "metadata": {
                            "questions": list(question_texts),
                            "question_fields": [question.field for question in questions[:2]],
                            "round": rounds + 1,
                            "max_rounds": self.max_clarification_rounds,
                            "missing_critical_fields": list(completeness.missing_fields),
                        },
                    },
                )
                return QualificationWorkflowResult(
                    event_id,
                    lead_id,
                    "CLARIFICATION_REQUIRED",
                    LeadStatus.AWAITING_CLARIFICATION.value,
                    qualification,
                    tuple(completeness.missing_fields),
                    question_texts,
                )

            event.processing_status = "QUALIFICATION_EXHAUSTED"
            event.processed_at = datetime.now(timezone.utc)
            repository.record_activity(
                lead_id,
                {
                    "activity_type": "CLARIFICATION_EXHAUSTED",
                    "description": "No additional clarification question will be asked",
                    "actor": "qualification_service",
                    "metadata": {
                        "missing_critical_fields": list(completeness.missing_fields),
                        "rounds": rounds,
                        "max_rounds": self.max_clarification_rounds,
                    },
                },
            )
            return QualificationWorkflowResult(
                event_id,
                lead_id,
                "CLARIFICATION_EXHAUSTED",
                status.value,
                qualification,
                tuple(completeness.missing_fields),
            )

    def _apply_safety_issue(
        self,
        session: Session,
        event: WebhookEvent,
        row: LeadRecord,
        event_id: UUID,
        lead_id: UUID,
        safety: str,
        qualification: Qualification | None = None,
        completeness: QualificationCompleteness | None = None,
    ) -> QualificationWorkflowResult:
        repository = SqlAlchemyLeadRepository(session)
        status = LeadStatus(row.status)
        if safety == "opt_out":
            row.opted_out = True
            target = LeadStatus.OPTED_OUT
            event.processing_status = "OPTED_OUT"
            activity_type = "OPT_OUT_REQUESTED"
            outcome = "OPT_OUT"
        else:
            target = LeadStatus.HANDED_OVER
            event.processing_status = "HUMAN_REVIEW_REQUIRED"
            activity_type = "HUMAN_REVIEW_REQUIRED"
            outcome = "HUMAN_REVIEW_REQUIRED"

        can_transition = status not in {
            LeadStatus.CLOSED,
            LeadStatus.HANDED_OVER,
            LeadStatus.OPTED_OUT,
        } or (safety == "opt_out" and status in {LeadStatus.CLOSED, LeadStatus.HANDED_OVER})
        if can_transition:
            LeadTransitionService(session).transition(
                lead_id, target, f"Deterministic safety check: {safety}", "qualification_service"
            )
        repository.record_activity(
            lead_id,
            {
                "activity_type": activity_type,
                "description": (
                    "Automation stopped for opt-out"
                    if safety == "opt_out"
                    else "Sensitive inquiry requires human review"
                ),
                "actor": "qualification_service",
                "metadata": {
                    "safety_reason": safety,
                    "event_id": str(event_id),
                    "missing_critical_fields": (
                        list(completeness.missing_fields) if completeness else []
                    ),
                },
            },
        )
        event.processed_at = datetime.now(timezone.utc)
        return QualificationWorkflowResult(
            event_id,
            lead_id,
            outcome,
            target.value if can_transition else status.value,
            qualification,
            tuple(completeness.missing_fields) if completeness else (),
            human_review_required=safety != "opt_out",
        )

    @staticmethod
    def _result_from_event(event: WebhookEvent, duplicate: bool) -> QualificationWorkflowResult:
        return QualificationWorkflowResult(
            UUID(event.id),
            UUID(event.lead_id) if event.lead_id else None,
            "DUPLICATE_EVENT" if duplicate else event.processing_status,
            duplicate=duplicate,
            human_review_required=event.processing_status
            in {"HUMAN_REVIEW_REQUIRED", "QUALIFICATION_FAILED", "IDENTITY_CONFLICT"},
        )


def merge_qualification(previous: Qualification | None, incoming: Qualification) -> Qualification:
    """Keep established values on null extraction; accept explicit new facts."""
    if previous is None:
        return incoming
    old = previous.model_dump()
    new = incoming.model_dump()
    fact_fields = (
        "need",
        "service_category",
        "budget_text",
        "budget_amount",
        "currency",
        "timeline",
        "decision_maker",
        "company",
        "company_size",
        "location",
        "language",
    )
    evidence_fields = {
        "need": {"need"},
        "service_category": {"service_category", "service"},
        "budget_text": {"budget_text", "budget"},
        "budget_amount": {"budget_amount", "budget"},
        "currency": {"currency", "budget"},
        "timeline": {"timeline"},
        "decision_maker": {"decision_maker"},
        "company": {"company"},
        "company_size": {"company_size"},
        "location": {"location"},
        "language": {"language"},
    }
    incoming_evidence = incoming.evidence
    for field in fact_fields:
        new_value = new[field]
        if new_value is None or (isinstance(new_value, str) and not new_value.strip()):
            new[field] = old[field]
        elif new_value != old[field] and old[field] is not None:
            supported = any(
                item.field_name.casefold() in evidence_fields[field] for item in incoming_evidence
            )
            if not supported:
                new[field] = old[field]

    if incoming.urgency.value == "UNKNOWN":
        new["urgency"] = previous.urgency
    if incoming.sensitive_category == SensitiveCategory.NONE:
        new["sensitive_category"] = previous.sensitive_category
    new["evidence"] = merge_evidence(previous, incoming)
    new["missing_critical_fields"] = list(
        dict.fromkeys(previous.missing_critical_fields + incoming.missing_critical_fields)
    )
    new["uncertainty_flags"] = list(
        dict.fromkeys(previous.uncertainty_flags + incoming.uncertainty_flags)
    )
    new["injection_suspected"] = previous.injection_suspected or incoming.injection_suspected
    new["opt_out_requested"] = previous.opt_out_requested or incoming.opt_out_requested
    new["consultation_requested"] = (
        previous.consultation_requested or incoming.consultation_requested
    )
    return Qualification.model_validate(new)


def merge_evidence(
    previous: Qualification,
    incoming: Qualification,
) -> list[dict[str, str]]:
    by_field = {item.field_name: item for item in previous.evidence}
    for item in incoming.evidence:
        by_field[item.field_name] = item
    return [item.model_dump() for item in by_field.values()]
