"""Atomic CRM integration for deterministic scoring, without delivery side effects."""

import hashlib
import json
from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.domain.enums import LeadStatus
from app.domain.models import Qualification, ScoreResult
from app.repositories.database import session_scope
from app.repositories.lead_repository import SqlAlchemyLeadRepository
from app.repositories.models import ActivityRecord, LeadRecord, WebhookEvent
from app.repositories.supporting import AuditLogRepository, ErrorQueueRepository
from app.services.lead_transition import LeadTransitionService
from app.services.qualification_policy import check_completeness
from app.services.safety_actions import enforce_opt_out
from app.services.scoring_engine import score_qualification
from app.services.scoring_rubric import LOW_CONFIDENCE_THRESHOLD


@dataclass(frozen=True)
class LeadScoringResult:
    outcome: str
    lead_id: UUID | None = None
    score_result: ScoreResult | None = None
    requires_human_review: bool = False
    qualification_digest: str | None = None


class LeadScoringService:
    """Persist score, transition and activity in one caller-owned transaction."""

    def __init__(self, session_factory: sessionmaker[Session]):
        self.session_factory = session_factory

    def score_event(self, event_id: UUID) -> LeadScoringResult:
        with session_scope(self.session_factory) as session:
            event = session.get(WebhookEvent, str(event_id))
            if event is None:
                return LeadScoringResult("EVENT_NOT_FOUND")
            if event.processing_status == "IDENTITY_CONFLICT":
                return LeadScoringResult(
                    "IDENTITY_CONFLICT",
                    _uuid(event.lead_id),
                    requires_human_review=True,
                )
            if event.processing_status not in {
                "QUALIFICATION_COMPLETE",
                "QUALIFICATION_EXHAUSTED",
                "CLARIFICATION_NO_RESPONSE",
            }:
                return LeadScoringResult("EVENT_NOT_READY", _uuid(event.lead_id))
            lead_id = _uuid(event.lead_id)
        if lead_id is None:
            return LeadScoringResult("EVENT_NOT_LINKED")
        return self.score_lead(lead_id, event_id=event_id)

    def score_lead(
        self,
        lead_id: UUID,
        expected_qualification_digest: str | None = None,
        *,
        event_id: UUID | None = None,
    ) -> LeadScoringResult:
        with session_scope(self.session_factory) as session:
            row = session.get(LeadRecord, str(lead_id))
            if row is None:
                return LeadScoringResult("LEAD_NOT_FOUND", lead_id)
            source_event = session.get(WebhookEvent, str(event_id)) if event_id else None
            status = LeadStatus(row.status)
            if status == LeadStatus.AWAITING_CLARIFICATION:
                return LeadScoringResult("AWAITING_CLARIFICATION", lead_id)
            if status in {LeadStatus.CLOSED, LeadStatus.HANDED_OVER, LeadStatus.OPTED_OUT}:
                return LeadScoringResult("PROTECTED_STATUS", lead_id)
            if row.opted_out:
                return LeadScoringResult("OPTED_OUT", lead_id)
            if status not in {LeadStatus.QUALIFYING, LeadStatus.SCORED}:
                return LeadScoringResult("LEAD_NOT_READY", lead_id)

            repository = SqlAlchemyLeadRepository(session)
            qualification = repository.get_qualification(lead_id)
            if qualification is None:
                return LeadScoringResult("QUALIFICATION_MISSING", lead_id)
            digest = _digest(qualification)
            if expected_qualification_digest and digest != expected_qualification_digest:
                return LeadScoringResult(
                    "STALE_QUALIFICATION", lead_id, qualification_digest=digest
                )
            if not _ready_for_scoring(session, lead_id, qualification):
                return LeadScoringResult("QUALIFICATION_INCOMPLETE", lead_id)

            if qualification.opt_out_requested:
                enforce_opt_out(
                    session,
                    row,
                    "Qualification records opt-out; automated outreach stopped",
                    "scoring_service",
                )
                repository.record_activity(
                    lead_id,
                    _activity(
                        "SCORING_BLOCKED", "Scoring stopped because opt-out was requested", digest
                    ),
                )
                return LeadScoringResult("OPTED_OUT", lead_id, qualification_digest=digest)
            if (
                qualification.injection_suspected
                or qualification.sensitive_category.value != "NONE"
            ):
                LeadTransitionService(session).transition(
                    lead_id,
                    LeadStatus.HANDED_OVER,
                    "Sensitive or injection-related inquiry requires human review",
                    "scoring_service",
                )
                repository.record_activity(
                    lead_id,
                    _activity(
                        "SCORING_REVIEW_REQUIRED",
                        "No automated score applied; human review required",
                        digest,
                    ),
                )
                reason = (
                    "prompt_injection"
                    if qualification.injection_suspected
                    else qualification.sensitive_category.value.casefold()
                )
                ErrorQueueRepository(session).add(
                    "HUMAN_REVIEW",
                    reason,
                    "Validated qualification safety signal requires human review",
                    lead_id=lead_id,
                    event_id=event_id,
                    recovery_metadata={"workflow_stage": "scoring_safety", "reason": reason},
                    failure_status="HUMAN_REVIEW",
                )
                AuditLogRepository(session).add(
                    "scoring_safety_review",
                    lead_id=lead_id,
                    correlation_ref=str(event_id) if event_id else None,
                    sanitized_model_output=qualification.model_dump(mode="json"),
                    decision="HUMAN_REVIEW_REQUIRED",
                    metadata={
                        "workflow_stage": "scoring_safety",
                        "source": source_event.source if source_event else row.source,
                        "event_id": str(event_id) if event_id else None,
                        "reason": reason,
                    },
                )
                return LeadScoringResult(
                    "HUMAN_REVIEW_REQUIRED",
                    lead_id,
                    requires_human_review=True,
                    qualification_digest=digest,
                )

            scoring_history = list(
                session.scalars(
                    select(ActivityRecord)
                    .where(
                        ActivityRecord.lead_id == str(lead_id),
                        ActivityRecord.activity_type.in_(["SCORING_COMPLETED", "SCORING_UPDATED"]),
                    )
                    .order_by(ActivityRecord.created_at.desc())
                ).all()
            )
            duplicate = next(
                (
                    item
                    for item in scoring_history
                    if (item.metadata_json or {}).get("qualification_digest") == digest
                ),
                None,
            )
            if duplicate:
                existing = repository.get_score(lead_id)
                return LeadScoringResult(
                    "ALREADY_SCORED",
                    lead_id,
                    existing,
                    bool(existing and existing.confidence <= LOW_CONFIDENCE_THRESHOLD),
                    digest,
                )

            score = score_qualification(qualification)
            session.expire(row, ["qualification"])
            current = repository.get_qualification(lead_id)
            if current is None or _digest(current) != digest:
                return LeadScoringResult(
                    "STALE_QUALIFICATION", lead_id, qualification_digest=digest
                )
            repository.save_score(lead_id, score)
            if status == LeadStatus.QUALIFYING:
                LeadTransitionService(session).transition(
                    lead_id,
                    LeadStatus.SCORED,
                    "Deterministic qualification scoring completed",
                    "scoring_service",
                )
            repository.record_activity(
                lead_id,
                _activity(
                    "SCORING_UPDATED" if scoring_history else "SCORING_COMPLETED",
                    score.reason,
                    digest,
                    numeric_score=score.numeric_score,
                    classification=score.score.value,
                    confidence=score.confidence,
                    rubric_version=score.rubric_version,
                    signals=score.signals,
                    requires_human_review=(score.confidence <= LOW_CONFIDENCE_THRESHOLD),
                ),
            )
            AuditLogRepository(session).add(
                "scoring",
                lead_id=lead_id,
                correlation_ref=str(event_id) if event_id else None,
                sanitized_model_output=qualification.model_dump(mode="json"),
                decision=score.reason,
                model_identifier=None,
                metadata={
                    "workflow_stage": "scoring",
                    "source": source_event.source if source_event else row.source,
                    "event_id": str(event_id) if event_id else None,
                    "rubric_version": score.rubric_version,
                    "numeric_score": score.numeric_score,
                    "classification": score.score.value,
                    "confidence": score.confidence,
                    "score_reason": score.reason,
                    "signals": score.signals,
                    "requires_human_review": score.confidence <= LOW_CONFIDENCE_THRESHOLD,
                },
            )
            if score.confidence <= LOW_CONFIDENCE_THRESHOLD:
                ErrorQueueRepository(session).add(
                    "HUMAN_REVIEW",
                    "low_confidence",
                    "Score confidence is at or below the human-review threshold",
                    lead_id=lead_id,
                    event_id=event_id,
                    recovery_metadata={
                        "workflow_stage": "scoring",
                        "confidence": score.confidence,
                        "threshold": LOW_CONFIDENCE_THRESHOLD,
                        "rubric_version": score.rubric_version,
                    },
                    failure_status="HUMAN_REVIEW",
                )
            return LeadScoringResult(
                "SCORED", lead_id, score, score.confidence <= LOW_CONFIDENCE_THRESHOLD, digest
            )


def _ready_for_scoring(session: Session, lead_id: UUID, qualification: Qualification) -> bool:
    if check_completeness(qualification).complete:
        return True
    return (
        session.scalar(
            select(ActivityRecord.id)
            .where(
                ActivityRecord.lead_id == str(lead_id),
                ActivityRecord.activity_type.in_(
                    ["CLARIFICATION_EXHAUSTED", "CLARIFICATION_NO_RESPONSE"]
                ),
            )
            .limit(1)
        )
        is not None
    )


def _digest(qualification: Qualification) -> str:
    canonical = json.dumps(
        qualification.model_dump(mode="json"), sort_keys=True, separators=(",", ":")
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _activity(kind: str, description: str, digest: str, **metadata: object) -> dict:
    return {
        "activity_type": kind,
        "description": description,
        "actor": "scoring_service",
        "metadata": {"qualification_digest": digest, **metadata},
    }


def _uuid(value: str | None) -> UUID | None:
    return UUID(value) if value else None
