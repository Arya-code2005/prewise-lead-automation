import re
from datetime import datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.domain.models import ActionResult
from app.repositories.models import (
    AuditLog,
    ErrorQueueRecord,
    LeadIdentity,
    OutboundAction,
    WebhookEvent,
)


def _redact(value):
    if isinstance(value, str):
        value = re.sub(
            r"(?i)(api[_-]?key|token|password|secret)\s*[:=]\s*[^\s,;]+", r"\1=[REDACTED]", value
        )
        return re.sub(r"\bsk-[A-Za-z0-9_-]{8,}\b", "[REDACTED_CREDENTIAL]", value)
    if isinstance(value, dict):
        return {key: _redact(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_redact(item) for item in value]
    return value


class IdentityRepository:
    def __init__(self, session: Session):
        self.session = session

    def add(
        self, lead_id: UUID, identity_type: str, value: str, namespace: str = "global"
    ) -> LeadIdentity:
        record = LeadIdentity(
            lead_id=str(lead_id),
            identity_type=identity_type,
            normalized_value=value.strip().casefold(),
            namespace=namespace,
        )
        self.session.add(record)
        self.session.flush()
        return record

    def find(
        self, identity_type: str, value: str, namespace: str = "global"
    ) -> LeadIdentity | None:
        return self.session.scalar(
            select(LeadIdentity).where(
                LeadIdentity.identity_type == identity_type,
                LeadIdentity.normalized_value == value.strip().casefold(),
                LeadIdentity.namespace == namespace,
            )
        )


class WebhookEventRepository:
    def __init__(self, session: Session):
        self.session = session

    def add(
        self,
        source: str,
        external_source_event_id: str | None,
        lead_id: UUID | None = None,
        payload: dict | None = None,
    ) -> WebhookEvent:
        event = WebhookEvent(
            source=source,
            external_source_event_id=external_source_event_id,
            lead_id=str(lead_id) if lead_id else None,
            payload_json=payload or {},
        )
        self.session.add(event)
        self.session.flush()
        return event

    def get(self, event_id: UUID) -> WebhookEvent | None:
        return self.session.get(WebhookEvent, str(event_id))


class OutboundActionRepository:
    def __init__(self, session: Session):
        self.session = session

    def add(self, result: ActionResult, attempt_count: int = 0) -> OutboundAction:
        row = OutboundAction(
            id=str(result.action_id),
            lead_id=str(result.lead_id),
            action_type=result.action_type.value,
            status=result.status.value,
            idempotency_key=result.idempotency_key,
            message=result.message,
            external_reference=result.external_reference,
            error=result.error,
            attempt_count=attempt_count,
            created_at=result.created_at,
        )
        self.session.add(row)
        self.session.flush()
        return row

    def get_by_idempotency_key(self, key: str) -> OutboundAction | None:
        return self.session.scalar(
            select(OutboundAction).where(OutboundAction.idempotency_key == key)
        )


class ErrorQueueRepository:
    OPEN_STATUSES = ("PENDING", "PROCESSING", "EXHAUSTED", "HUMAN_REVIEW")

    def __init__(self, session: Session):
        self.session = session

    def add(
        self,
        operation_type: str,
        error_code: str,
        description: str,
        lead_id: UUID | None = None,
        event_id: UUID | None = None,
        attempt_count: int = 0,
        max_attempts: int = 3,
        retry_eligible_at: datetime | None = None,
        action_id: UUID | None = None,
        recovery_metadata: dict | None = None,
        failure_status: str = "PENDING",
    ) -> ErrorQueueRecord:
        query = select(ErrorQueueRecord).where(
            ErrorQueueRecord.operation_type == operation_type,
            ErrorQueueRecord.failure_status.in_(self.OPEN_STATUSES),
        )
        query = query.where(
            ErrorQueueRecord.lead_id == (str(lead_id) if lead_id else None),
            ErrorQueueRecord.event_id == (str(event_id) if event_id else None),
            ErrorQueueRecord.action_id == (str(action_id) if action_id else None),
        )
        existing = self.session.scalar(query)
        if existing is not None:
            existing.attempt_count = max(existing.attempt_count, attempt_count)
            existing.max_attempts = max_attempts
            existing.retry_eligible_at = retry_eligible_at
            existing.recovery_metadata = _redact(recovery_metadata)
            existing.failure_status = failure_status
            existing.error_code = error_code
            existing.description = _redact(description[:2000])
            self.session.flush()
            return existing
        row = ErrorQueueRecord(
            lead_id=str(lead_id) if lead_id else None,
            event_id=str(event_id) if event_id else None,
            action_id=str(action_id) if action_id else None,
            operation_type=operation_type,
            error_code=error_code,
            description=_redact(description[:2000]),
            attempt_count=attempt_count,
            max_attempts=max_attempts,
            retry_eligible_at=retry_eligible_at,
            recovery_metadata=_redact(recovery_metadata),
            failure_status=failure_status,
        )
        self.session.add(row)
        self.session.flush()
        return row

    def get(self, error_id: UUID) -> ErrorQueueRecord | None:
        return self.session.get(ErrorQueueRecord, str(error_id))

    def unresolved(self, limit: int = 100) -> list[ErrorQueueRecord]:
        return list(
            self.session.scalars(
                select(ErrorQueueRecord)
                .where(ErrorQueueRecord.failure_status.in_(self.OPEN_STATUSES))
                .order_by(ErrorQueueRecord.created_at)
                .limit(max(1, min(limit, 1000)))
            ).all()
        )

    def resolve_for_action(self, action_id: UUID, attempt_count: int | None = None) -> int:
        rows = self.session.scalars(
            select(ErrorQueueRecord).where(
                ErrorQueueRecord.action_id == str(action_id),
                ErrorQueueRecord.failure_status.in_(self.OPEN_STATUSES),
            )
        ).all()
        for row in rows:
            row.failure_status = "RESOLVED"
            row.retry_eligible_at = None
            if attempt_count is not None:
                row.attempt_count = max(row.attempt_count, attempt_count)
        self.session.flush()
        return len(rows)

    def resolve_for_event(self, event_id: UUID, operation_type: str | None = None) -> int:
        query = select(ErrorQueueRecord).where(
            ErrorQueueRecord.event_id == str(event_id),
            ErrorQueueRecord.failure_status.in_(self.OPEN_STATUSES),
        )
        if operation_type:
            query = query.where(ErrorQueueRecord.operation_type == operation_type)
        rows = self.session.scalars(query).all()
        for row in rows:
            row.failure_status = "RESOLVED"
            row.retry_eligible_at = None
        self.session.flush()
        return len(rows)


class AuditLogRepository:
    def __init__(self, session: Session):
        self.session = session

    def add(
        self,
        operation: str,
        lead_id: UUID | None = None,
        correlation_ref: str | None = None,
        masked_input: dict | None = None,
        sanitized_model_output: dict | None = None,
        decision: str | None = None,
        action: str | None = None,
        model_identifier: str | None = None,
        prompt_version: str | None = None,
        latency_ms: float | None = None,
        token_usage: dict | None = None,
    ) -> AuditLog:
        row = AuditLog(
            lead_id=str(lead_id) if lead_id else None,
            correlation_ref=correlation_ref,
            operation=operation,
            masked_input=_redact(masked_input),
            sanitized_model_output=_redact(sanitized_model_output),
            decision=decision,
            action=action,
            model_identifier=model_identifier,
            prompt_version=prompt_version,
            latency_ms=latency_ms,
            token_usage=token_usage,
        )
        self.session.add(row)
        self.session.flush()
        return row
