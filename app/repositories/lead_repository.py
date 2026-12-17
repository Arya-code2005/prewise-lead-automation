import json
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.domain.enums import LeadSource
from app.domain.models import Contact, NormalizedLead, Qualification, ScoreResult
from app.repositories.models import ActivityRecord, LeadIdentity, LeadRecord


class SqlAlchemyLeadRepository:
    """Repository methods flush but do not commit; caller owns the transaction."""

    def __init__(self, session: Session):
        self.session = session

    def get_by_id(self, lead_id: UUID) -> NormalizedLead | None:
        row = self.session.get(LeadRecord, str(lead_id))
        return self._to_domain(row) if row else None

    def find_by_contact(self, contact: Contact) -> list[NormalizedLead]:
        terms = []
        for kind, value in (
            ("email", contact.email),
            ("phone", contact.phone),
            ("instagram_handle", contact.instagram_handle),
        ):
            if value:
                terms.append(
                    select(LeadIdentity.lead_id).where(
                        LeadIdentity.identity_type == kind,
                        LeadIdentity.normalized_value == value.strip().casefold(),
                    )
                )
        if not terms:
            return []
        ids = set().union(*(set(self.session.scalars(term).all()) for term in terms))
        rows = (
            self.session.scalars(select(LeadRecord).where(LeadRecord.id.in_(ids))).all()
            if ids
            else []
        )
        return [self._to_domain(row) for row in rows]

    def create(self, lead: NormalizedLead) -> NormalizedLead:
        contact = lead.contact
        row = LeadRecord(
            id=str(lead.lead_id),
            source=lead.source.value,
            source_event_id=lead.source_event_id,
            name=contact.name,
            email=contact.email,
            phone=contact.phone,
            instagram_handle=contact.instagram_handle,
            message=lead.message,
            received_at=lead.received_at,
            metadata_json=lead.metadata,
        )
        self.session.add(row)
        for kind, val in (
            ("email", contact.email),
            ("phone", contact.phone),
            ("instagram_handle", contact.instagram_handle),
        ):
            if val:
                self.session.add(
                    LeadIdentity(
                        lead_id=row.id,
                        identity_type=kind,
                        normalized_value=val.strip().casefold(),
                        namespace=lead.source.value,
                    )
                )
        self.session.flush()
        return lead

    def update(self, lead: NormalizedLead) -> NormalizedLead:
        row = self.session.get(LeadRecord, str(lead.lead_id))
        if row is None:
            raise LookupError(f"Lead not found: {lead.lead_id}")
        row.source, row.source_event_id, row.message = (
            lead.source.value,
            lead.source_event_id,
            lead.message,
        )
        row.received_at, row.metadata_json = lead.received_at, lead.metadata
        row.name, row.email, row.phone = lead.contact.name, lead.contact.email, lead.contact.phone
        row.instagram_handle = lead.contact.instagram_handle
        row.updated_at = datetime.now(lead.received_at.tzinfo)
        self.session.flush()
        return lead

    def save_qualification(self, lead_id: UUID, qualification: Qualification) -> None:
        row = self.session.get(LeadRecord, str(lead_id))
        if row is None:
            raise LookupError(f"Lead not found: {lead_id}")
        row.qualification = qualification.model_dump(mode="json")
        row.evidence = [item.model_dump(mode="json") for item in qualification.evidence]
        self.session.flush()

    def get_qualification(self, lead_id: UUID) -> Qualification | None:
        row = self.session.get(LeadRecord, str(lead_id))
        if row is None or row.qualification is None:
            return None
        return Qualification.model_validate_json(json.dumps(row.qualification))

    def save_score(self, lead_id: UUID, score: ScoreResult) -> None:
        row = self.session.get(LeadRecord, str(lead_id))
        if row is None:
            raise LookupError(f"Lead not found: {lead_id}")
        row.classification = score.score.value
        row.numeric_score = score.numeric_score
        row.score_reason = score.reason
        row.confidence = score.confidence
        row.score_signals = score.signals
        row.rubric_version = score.rubric_version
        self.session.flush()

    def get_score(self, lead_id: UUID) -> ScoreResult | None:
        row = self.session.get(LeadRecord, str(lead_id))
        if row is None or row.classification is None:
            return None
        return ScoreResult(
            score=row.classification,
            numeric_score=row.numeric_score,
            reason=row.score_reason,
            confidence=row.confidence,
            signals=row.score_signals or [],
            rubric_version=row.rubric_version,
        )

    def record_activity(self, lead_id: UUID, activity: dict) -> None:
        self.session.add(
            ActivityRecord(
                lead_id=str(lead_id),
                activity_type=activity["activity_type"],
                description=activity.get("description", ""),
                actor=activity.get("actor"),
                metadata_json=activity.get("metadata", {}),
            )
        )
        self.session.flush()

    def get_activity_history(self, lead_id: UUID) -> list[ActivityRecord]:
        return list(
            self.session.scalars(
                select(ActivityRecord)
                .where(ActivityRecord.lead_id == str(lead_id))
                .order_by(ActivityRecord.created_at)
            ).all()
        )

    @staticmethod
    def _to_domain(row: LeadRecord) -> NormalizedLead:
        received_at = row.received_at
        if received_at.tzinfo is None:
            received_at = received_at.replace(tzinfo=timezone.utc)
        return NormalizedLead(
            lead_id=UUID(row.id),
            source=LeadSource(row.source),
            source_event_id=row.source_event_id,
            received_at=received_at,
            contact=Contact(
                name=row.name,
                email=row.email,
                phone=row.phone,
                instagram_handle=row.instagram_handle,
            ),
            message=row.message,
            metadata=row.metadata_json or {},
        )
