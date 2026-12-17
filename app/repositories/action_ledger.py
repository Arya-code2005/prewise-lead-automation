"""Durable action reservation and results using the existing outbound_actions table."""

import json
from datetime import datetime, timezone
from uuid import UUID, uuid4

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.repositories.models import OutboundAction


class ActionLedgerRepository:
    """Flush-only action ledger; the caller owns the transaction."""

    def __init__(self, session: Session):
        self.session = session

    def get(self, idempotency_key: str) -> OutboundAction | None:
        return self.session.scalar(
            select(OutboundAction).where(OutboundAction.idempotency_key == idempotency_key)
        )

    def reserve(
        self,
        lead_id: UUID,
        action_type: str,
        idempotency_key: str,
        message: str | None,
        *,
        status: str = "PENDING",
    ) -> tuple[OutboundAction, bool]:
        existing = self.get(idempotency_key)
        if existing is not None:
            return existing, False
        row = OutboundAction(
            id=str(uuid4()),
            lead_id=str(lead_id),
            action_type=action_type,
            status=status,
            idempotency_key=idempotency_key,
            message=message,
            attempt_count=1 if status == "PENDING" else 0,
            created_at=datetime.now(timezone.utc),
        )
        self.session.add(row)
        self.session.flush()
        return row, True

    def update_result(
        self,
        action: OutboundAction,
        *,
        status: str,
        external_reference: str | None = None,
        error: str | None = None,
    ) -> None:
        action.status = status
        action.external_reference = external_reference
        action.error = error
        action.updated_at = datetime.now(timezone.utc)
        self.session.flush()

    def message_count(self, lead_id: UUID) -> int:
        return int(
            self.session.scalar(
                select(func.coalesce(func.sum(OutboundAction.attempt_count), 0))
                .select_from(OutboundAction)
                .where(
                    OutboundAction.lead_id == str(lead_id),
                    OutboundAction.action_type.like("MESSAGE_%"),
                    OutboundAction.status.in_(("PENDING", "SUCCESS", "FAILED")),
                )
            )
            or 0
        )

    def booking_for_lead(self, lead_id: UUID) -> OutboundAction | None:
        return self.session.scalar(
            select(OutboundAction)
            .where(
                OutboundAction.lead_id == str(lead_id),
                OutboundAction.action_type == "CALENDAR_BOOKING",
                OutboundAction.status.in_(("PENDING", "SUCCESS")),
            )
            .order_by(OutboundAction.created_at.desc())
        )


def action_result_from_record(row: OutboundAction):
    """Rehydrate the existing ActionResult contract from a persisted action."""
    from app.domain.enums import ActionStatus
    from app.domain.models import ActionResult

    message = row.message
    try:
        payload = json.loads(message) if message else None
    except json.JSONDecodeError:
        payload = None
    if isinstance(payload, dict) and isinstance(payload.get("content"), str):
        message = payload["content"]
    created_at = row.created_at
    if created_at.tzinfo is None or created_at.utcoffset() is None:
        created_at = created_at.replace(tzinfo=timezone.utc)
    return ActionResult(
        action_id=UUID(row.id),
        lead_id=UUID(row.lead_id),
        action_type=_route_for_action(row.action_type),
        status=ActionStatus(row.status),
        idempotency_key=row.idempotency_key,
        message=message,
        external_reference=row.external_reference,
        error=row.error,
        created_at=created_at,
    )


def _route_for_action(action_type: str):
    from app.domain.enums import RouteType

    if action_type in {
        "CALENDAR_BOOKING",
        "MESSAGE_HOT_INVITATION",
        "MESSAGE_BOOKING_CONFIRMATION",
    }:
        return RouteType.BOOK_CONSULTATION
    if action_type == "MESSAGE_WARM_FOLLOWUP":
        return RouteType.FOLLOW_UP
    if action_type == "MESSAGE_COLD_NURTURE":
        return RouteType.NURTURE
    if action_type == "MESSAGE_CLARIFICATION":
        return RouteType.FOLLOW_UP
    return RouteType.NO_ACTION
