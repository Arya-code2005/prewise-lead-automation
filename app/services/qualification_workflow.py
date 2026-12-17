"""Transactional orchestration for qualification and clarifications."""

import logging
import os
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session, sessionmaker

from app.capture.resolution import IdentityResolutionService, ResolutionOutcome
from app.capture.service import CaptureService
from app.domain.enums import LeadStatus, SensitiveCategory
from app.domain.models import NormalizedLead, Qualification
from app.repositories.database import session_scope
from app.repositories.lead_repository import SqlAlchemyLeadRepository
from app.repositories.models import ActivityRecord, ErrorQueueRecord, LeadRecord, WebhookEvent
from app.repositories.supporting import (
    AuditLogRepository,
    ErrorQueueRepository,
    WebhookEventRepository,
)
from app.services.lead_transition import LeadTransitionService
from app.services.qualification_extraction import ExtractionResult, QualificationExtractionService
from app.services.qualification_policy import (
    QualificationCompleteness,
    check_completeness,
    detect_safety_issue,
    questions_for_missing_fields,
)
from app.services.safety_actions import enforce_opt_out

logger = logging.getLogger(__name__)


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
        try:
            return self._process_event(event_id)
        except OperationalError as exc:
            # Do not stringify a DB exception: drivers may include connection details.
            logger.warning(
                "qualification database operation unavailable event_id=%s error_type=%s",
                event_id,
                type(exc).__name__,
            )
            return QualificationWorkflowResult(event_id, None, "DATABASE_UNAVAILABLE")

    def recover_stale_event(
        self, event_id: UUID, stale_after_seconds: int | None = None
    ) -> QualificationWorkflowResult:
        """Explicitly reclaim stale in-progress extraction after rechecking CRM state."""
        threshold = max(
            1,
            stale_after_seconds
            if stale_after_seconds is not None
            else int(os.getenv("QUALIFICATION_STALE_AFTER_SECONDS", "900")),
        )
        now = datetime.now(timezone.utc)
        with session_scope(self.session_factory) as session:
            event = session.get(WebhookEvent, str(event_id))
            if event is None:
                return QualificationWorkflowResult(event_id, None, "EVENT_NOT_FOUND")
            if event.processing_status != "QUALIFICATION_IN_PROGRESS":
                return QualificationWorkflowResult(
                    event_id,
                    UUID(event.lead_id) if event.lead_id else None,
                    "EVENT_NOT_INTERRUPTED",
                    status=event.processing_status,
                )
            started = event.processing_started_at
            if started is None:
                return QualificationWorkflowResult(
                    event_id,
                    UUID(event.lead_id) if event.lead_id else None,
                    "RECOVERY_TIME_UNKNOWN",
                    human_review_required=True,
                )
            if started.tzinfo is None or started.utcoffset() is None:
                started = started.replace(tzinfo=timezone.utc)
            age = (now - started).total_seconds()
            if age < threshold:
                return QualificationWorkflowResult(
                    event_id,
                    UUID(event.lead_id) if event.lead_id else None,
                    "EVENT_NOT_STALE",
                )
            lead_id = UUID(event.lead_id) if event.lead_id else None
            row = session.get(LeadRecord, event.lead_id) if lead_id else None
            if (
                row is None
                or row.opted_out
                or row.status != LeadStatus.QUALIFYING.value
                or session.get(WebhookEvent, str(event_id)).processing_status
                != "QUALIFICATION_IN_PROGRESS"
            ):
                event.processing_status = "QUALIFICATION_BLOCKED"
                event.processing_started_at = None
                return QualificationWorkflowResult(
                    event_id,
                    lead_id,
                    "RECOVERY_BLOCKED_BY_CURRENT_STATE",
                    row.status if row else None,
                    human_review_required=True,
                )
            claimed = session.execute(
                update(WebhookEvent)
                .where(
                    WebhookEvent.id == str(event_id),
                    WebhookEvent.processing_status == "QUALIFICATION_IN_PROGRESS",
                    WebhookEvent.processing_started_at == event.processing_started_at,
                )
                .values(processing_status="RECOVERY_READY", processing_started_at=None)
            )
            if claimed.rowcount != 1:
                return QualificationWorkflowResult(event_id, lead_id, "RECOVERY_CLAIM_LOST")
            SqlAlchemyLeadRepository(session).record_activity(
                lead_id,
                {
                    "activity_type": "QUALIFICATION_RECOVERY_CLAIMED",
                    "description": "Stale extraction was explicitly reclaimed for bounded retry",
                    "actor": "recovery_service",
                    "metadata": {"event_id": str(event_id), "stale_age_seconds": int(age)},
                },
            )
            ErrorQueueRepository(session).add(
                "QUALIFICATION_INTERRUPTED",
                "stale_in_progress",
                "Stale qualification event explicitly reclaimed for recovery",
                lead_id=lead_id,
                event_id=event_id,
                attempt_count=1,
                max_attempts=1,
                recovery_metadata={"stale_age_seconds": int(age)},
                failure_status="PROCESSING",
            )

        result = self.process_event(event_id)
        if result.outcome != "DATABASE_UNAVAILABLE":
            with session_scope(self.session_factory) as session:
                ErrorQueueRepository(session).resolve_for_event(
                    event_id, "QUALIFICATION_INTERRUPTED"
                )
        return result

    def retry_deferred_event(self, event_id: UUID) -> QualificationWorkflowResult:
        """Release a due long Retry-After event to one explicit workflow attempt."""
        now = datetime.now(timezone.utc)
        with session_scope(self.session_factory) as session:
            event = session.get(WebhookEvent, str(event_id))
            if event is None:
                return QualificationWorkflowResult(event_id, None, "EVENT_NOT_FOUND")
            failure = session.scalar(
                select(ErrorQueueRecord).where(
                    ErrorQueueRecord.event_id == str(event_id),
                    ErrorQueueRecord.operation_type == "QUALIFICATION_RETRY",
                    ErrorQueueRecord.failure_status == "PENDING",
                )
            )
            if failure is None:
                return QualificationWorkflowResult(
                    event_id,
                    UUID(event.lead_id) if event.lead_id else None,
                    "NO_RETRY_PENDING",
                    status=event.processing_status,
                )
            if failure.attempt_count >= failure.max_attempts:
                failure.failure_status = "EXHAUSTED"
                row = session.get(LeadRecord, event.lead_id) if event.lead_id else None
                if row and LeadStatus(row.status) == LeadStatus.QUALIFYING:
                    LeadTransitionService(session).transition(
                        UUID(row.id),
                        LeadStatus.HANDED_OVER,
                        "Deferred qualification retry budget exhausted",
                        "recovery_service",
                    )
                event.processing_status = "QUALIFICATION_FAILED"
                return QualificationWorkflowResult(
                    event_id,
                    UUID(event.lead_id) if event.lead_id else None,
                    "RETRY_EXHAUSTED",
                    row.status if row else None,
                    human_review_required=True,
                )
            due = failure.retry_eligible_at
            if due and (due.tzinfo is None or due.utcoffset() is None):
                due = due.replace(tzinfo=timezone.utc)
            if due and due > now:
                return QualificationWorkflowResult(
                    event_id, UUID(event.lead_id) if event.lead_id else None, "RETRY_NOT_DUE"
                )
            row = session.get(LeadRecord, event.lead_id) if event.lead_id else None
            if (
                row is None
                or row.opted_out
                or row.status != LeadStatus.QUALIFYING.value
                or event.processing_status != "RETRY_PENDING"
            ):
                failure.failure_status = "HUMAN_REVIEW"
                return QualificationWorkflowResult(
                    event_id,
                    UUID(event.lead_id) if event.lead_id else None,
                    "RETRY_BLOCKED_BY_CURRENT_STATE",
                    row.status if row else None,
                    human_review_required=True,
                )
            event.processing_status = "RECOVERY_READY"
            failure.attempt_count += 1
            failure.failure_status = "PROCESSING"
            session.add(
                ActivityRecord(
                    lead_id=row.id,
                    activity_type="QUALIFICATION_RETRY_RELEASED",
                    description="Deferred provider retry released after Retry-After delay",
                    actor="recovery_service",
                    metadata_json={"event_id": str(event_id)},
                )
            )

        result = self.process_event(event_id)
        with session_scope(self.session_factory) as session:
            errors = ErrorQueueRepository(session)
            if result.outcome in {
                "QUALIFICATION_COMPLETE",
                "CLARIFICATION_REQUIRED",
                "CLARIFICATION_EXHAUSTED",
            }:
                errors.resolve_for_event(event_id, "QUALIFICATION_RETRY")
            elif result.outcome != "DATABASE_UNAVAILABLE":
                current = session.scalar(
                    select(ErrorQueueRecord).where(
                        ErrorQueueRecord.event_id == str(event_id),
                        ErrorQueueRecord.operation_type == "QUALIFICATION_RETRY",
                    )
                )
                if current:
                    current.failure_status = "HUMAN_REVIEW"
        return result

    def _process_event(self, event_id: UUID) -> QualificationWorkflowResult:
        """Resolve and claim an event, run extraction, then recheck and persist."""
        with session_scope(self.session_factory) as session:
            event = session.get(WebhookEvent, str(event_id))
            if event is None:
                raise LookupError(f"Captured event not found: {event_id}")
            if event.processing_status in self._terminal_event_states:
                return self._result_from_event(event, duplicate=True)
            recovery_claim = event.processing_status == "RECOVERY_READY"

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
                .values(
                    processing_status="QUALIFICATION_IN_PROGRESS",
                    processing_started_at=datetime.now(timezone.utc),
                )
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
            safety = detect_safety_issue(
                normalized.message, additional_untrusted_text=_untrusted_fields(normalized)
            )
            if safety is not None:
                if status in {LeadStatus.CLOSED, LeadStatus.HANDED_OVER} and safety != "opt_out":
                    event.processing_status = "QUALIFICATION_SKIPPED_PROTECTED"
                    return QualificationWorkflowResult(
                        event_id, lead_id, "PROTECTED_STATUS", status.value, duplicate=True
                    )
                return self._apply_safety_issue(
                    session, event, lead_row, event_id, lead_id, safety, normalized=normalized
                )

            if status in {LeadStatus.CLOSED, LeadStatus.HANDED_OVER}:
                event.processing_status = "QUALIFICATION_SKIPPED_PROTECTED"
                return QualificationWorkflowResult(
                    event_id, lead_id, "PROTECTED_STATUS", status.value, duplicate=True
                )

            eligible_statuses = {LeadStatus.NEW, LeadStatus.AWAITING_CLARIFICATION}
            if recovery_claim:
                eligible_statuses.add(LeadStatus.QUALIFYING)
            if status not in eligible_statuses:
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
                event.processing_started_at = None
                return QualificationWorkflowResult(
                    event_id,
                    lead_id,
                    "STATUS_CHANGED_DURING_EXTRACTION",
                    status.value,
                    duplicate=True,
                )

            repository = SqlAlchemyLeadRepository(session)
            if not result.success or result.qualification is None:
                if result.retry_after_seconds is not None:
                    due = datetime.now(timezone.utc) + timedelta(seconds=result.retry_after_seconds)
                    event.processing_status = "RETRY_PENDING"
                    event.processing_started_at = None
                    event.error_details = result.error_code or "rate_limit"
                    ErrorQueueRepository(session).add(
                        "QUALIFICATION_RETRY",
                        result.failure_category or "rate_limit",
                        "Provider retry deferred until its Retry-After time; no output fabricated",
                        lead_id=lead_id,
                        event_id=event_id,
                        attempt_count=result.attempts,
                        max_attempts=self.extraction.max_attempts,
                        retry_eligible_at=due,
                        recovery_metadata={
                            "provider": getattr(self.extraction.client, "provider", "unknown"),
                            "model": result.model_id,
                            "prompt_version": result.prompt_version,
                            "failure_category": result.failure_category,
                            "http_status": result.http_status,
                            "latency_ms": result.latency_ms,
                            "token_usage": result.token_usage,
                        },
                        failure_status="PENDING",
                    )
                    repository.record_activity(
                        lead_id,
                        {
                            "activity_type": "QUALIFICATION_RETRY_DEFERRED",
                            "description": (
                                "Provider Retry-After exceeds inline backoff; recovery deferred"
                            ),
                            "actor": "qualification_service",
                            "metadata": {
                                "event_id": str(event_id),
                                "retry_eligible_at": due.isoformat(),
                                "failure_category": result.failure_category,
                            },
                        },
                    )
                    return QualificationWorkflowResult(
                        event_id, lead_id, "RETRY_DEFERRED", status.value
                    )
                LeadTransitionService(session).transition(
                    lead_id,
                    LeadStatus.HANDED_OVER,
                    "Qualification extraction failed; human review required",
                    "qualification_service",
                )
                event.processing_status = "QUALIFICATION_FAILED"
                event.processing_started_at = None
                event.error_details = result.error_code or "extraction_failed"
                repository.record_activity(
                    lead_id,
                    {
                        "activity_type": "QUALIFICATION_FAILED",
                        "description": "Extraction failed; no qualification values were fabricated",
                        "actor": "qualification_service",
                        "metadata": {
                            "error_code": result.error_code or "extraction_failed",
                            "provider": getattr(self.extraction.client, "provider", "unknown"),
                            "model": result.model_id,
                            "prompt_version": result.prompt_version,
                            "attempts": result.attempts,
                            "failure_category": result.failure_category,
                            "http_status": result.http_status,
                            "latency_ms": result.latency_ms,
                            "token_usage": result.token_usage,
                        },
                    },
                )
                ErrorQueueRepository(session).add(
                    "QUALIFICATION_EXTRACTION",
                    result.failure_category or result.error_code or "extraction_failed",
                    "Qualification extraction failed after bounded attempts; human review required",
                    lead_id=lead_id,
                    event_id=event_id,
                    attempt_count=result.attempts,
                    max_attempts=self.extraction.max_attempts,
                    recovery_metadata={
                        "provider": getattr(self.extraction.client, "provider", "unknown"),
                        "model": result.model_id,
                        "prompt_version": result.prompt_version,
                        "failure_category": result.failure_category,
                        "http_status": result.http_status,
                        "latency_ms": result.latency_ms,
                        "token_usage": result.token_usage,
                    },
                    failure_status="HUMAN_REVIEW",
                )
                AuditLogRepository(session).add(
                    "qualification",
                    lead_id=lead_id,
                    correlation_ref=str(event_id),
                    masked_input={
                        "source": event.source,
                        "event_id": event.id,
                        "inquiry": normalized.message,
                        "contact": normalized.contact.model_dump(),
                        "form_fields": {
                            key: normalized.metadata.get(key)
                            for key in ("company", "location", "service_interest")
                        },
                    },
                    decision="EXTRACTION_FAILED_HUMAN_REVIEW",
                    model_identifier=result.model_id,
                    prompt_version=result.prompt_version,
                    latency_ms=result.latency_ms,
                    token_usage=result.token_usage,
                    metadata={
                        "workflow_stage": "qualification",
                        "source": event.source,
                        "event_id": event.id,
                        "provider": getattr(self.extraction.client, "provider", "unknown"),
                        "failure_category": result.failure_category,
                        "attempt": result.attempts,
                        "http_status": result.http_status,
                    },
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
                masked_input={
                    "source": event.source,
                    "event_id": event.id,
                    "inquiry": normalized.message,
                    "contact": normalized.contact.model_dump(),
                    "form_fields": {
                        key: normalized.metadata.get(key)
                        for key in ("company", "location", "service_interest")
                    },
                },
                sanitized_model_output=qualification.model_dump(mode="json"),
                decision="VALIDATED_QUALIFICATION",
                model_identifier=result.model_id,
                prompt_version=result.prompt_version,
                latency_ms=result.latency_ms,
                token_usage=result.token_usage,
                metadata={
                    "workflow_stage": "qualification",
                    "source": event.source,
                    "event_id": event.id,
                    "provider": getattr(self.extraction.client, "provider", "unknown"),
                    "uncertainty_flags": qualification.uncertainty_flags,
                    "safety_signals": {
                        "sensitive_category": qualification.sensitive_category.value,
                        "injection_suspected": qualification.injection_suspected,
                        "opt_out_requested": qualification.opt_out_requested,
                    },
                },
            )

            safety = detect_safety_issue(
                normalized.message,
                qualification,
                additional_untrusted_text=_untrusted_fields(normalized),
            )
            if safety is not None:
                return self._apply_safety_issue(
                    session,
                    event,
                    row,
                    event_id,
                    lead_id,
                    safety,
                    qualification,
                    completeness,
                    normalized,
                )

            if not completeness.missing_fields:
                event.processing_status = "QUALIFICATION_COMPLETE"
                event.processing_started_at = None
                event.processed_at = datetime.now(timezone.utc)
                AuditLogRepository(session).add(
                    "qualification_decision",
                    lead_id=lead_id,
                    correlation_ref=str(event_id),
                    decision="QUALIFICATION_COMPLETE",
                    model_identifier=result.model_id,
                    prompt_version=result.prompt_version,
                    latency_ms=result.latency_ms,
                    token_usage=result.token_usage,
                    metadata={
                        "workflow_stage": "qualification",
                        "source": event.source,
                        "event_id": event.id,
                        "provider": getattr(self.extraction.client, "provider", "unknown"),
                    },
                )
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
                event.processing_started_at = None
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
                AuditLogRepository(session).add(
                    "qualification_decision",
                    lead_id=lead_id,
                    correlation_ref=str(event_id),
                    decision="CLARIFICATION_REQUIRED",
                    model_identifier=result.model_id,
                    prompt_version=result.prompt_version,
                    latency_ms=result.latency_ms,
                    token_usage=result.token_usage,
                    metadata={
                        "workflow_stage": "qualification",
                        "source": event.source,
                        "event_id": event.id,
                        "missing_critical_fields": list(completeness.missing_fields),
                        "question_fields": [question.field for question in questions[:2]],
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
            event.processing_started_at = None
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
            AuditLogRepository(session).add(
                "qualification_decision",
                lead_id=lead_id,
                correlation_ref=str(event_id),
                decision="QUALIFICATION_EXHAUSTED",
                model_identifier=result.model_id,
                prompt_version=result.prompt_version,
                latency_ms=result.latency_ms,
                token_usage=result.token_usage,
                metadata={
                    "workflow_stage": "qualification",
                    "source": event.source,
                    "event_id": event.id,
                    "missing_critical_fields": list(completeness.missing_fields),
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
        normalized: NormalizedLead | None = None,
    ) -> QualificationWorkflowResult:
        repository = SqlAlchemyLeadRepository(session)
        status = LeadStatus(row.status)
        if safety == "opt_out":
            target = LeadStatus.OPTED_OUT
            event.processing_status = "OPTED_OUT"
            activity_type = "OPT_OUT_REQUESTED"
            outcome = "OPT_OUT"
            enforce_opt_out(
                session,
                row,
                "Customer requested opt-out; automated outreach stopped",
                "qualification_service",
            )
        else:
            target = LeadStatus.HANDED_OVER
            event.processing_status = "HUMAN_REVIEW_REQUIRED"
            activity_type = "HUMAN_REVIEW_REQUIRED"
            outcome = "HUMAN_REVIEW_REQUIRED"

        can_transition = safety != "opt_out" and status not in {
            LeadStatus.CLOSED,
            LeadStatus.HANDED_OVER,
            LeadStatus.OPTED_OUT,
        }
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
        if safety != "opt_out":
            ErrorQueueRepository(session).add(
                "HUMAN_REVIEW",
                safety,
                "Safety policy requires human review; automated workflow stopped",
                lead_id=lead_id,
                event_id=event_id,
                recovery_metadata={"workflow_stage": "qualification_safety", "reason": safety},
                failure_status="HUMAN_REVIEW",
            )
        AuditLogRepository(session).add(
            "safety_decision",
            lead_id=lead_id,
            correlation_ref=str(event_id),
            masked_input={
                "source": event.source,
                "event_id": event.id,
                "inquiry": normalized.message if normalized else None,
                "contact": normalized.contact.model_dump() if normalized else None,
                "form_fields": {
                    key: normalized.metadata.get(key)
                    for key in ("company", "location", "service_interest")
                }
                if normalized
                else None,
            },
            decision="OPT_OUT" if safety == "opt_out" else "HUMAN_REVIEW_REQUIRED",
            metadata={
                "workflow_stage": "qualification_safety",
                "safety_signal": safety,
                "event_status": event.processing_status,
                "lead_status": row.status,
            },
        )
        event.processed_at = datetime.now(timezone.utc)
        event.processing_started_at = None
        return QualificationWorkflowResult(
            event_id,
            lead_id,
            outcome,
            row.status,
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


def _untrusted_fields(lead: NormalizedLead) -> tuple[str, ...]:
    contact_values = tuple(
        value for value in lead.contact.model_dump().values() if isinstance(value, str)
    )
    metadata_values = tuple(
        value
        for key in ("company", "location", "service_interest")
        if isinstance((value := lead.metadata.get(key)), str)
    )
    return contact_values + metadata_values
