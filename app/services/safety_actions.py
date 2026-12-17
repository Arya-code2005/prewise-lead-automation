"""Shared state mutations for opt-out and pending customer-visible work."""

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.domain.enums import LeadStatus
from app.domain.state_machine import can_transition
from app.repositories.models import ActivityRecord, LeadRecord, OutboundAction
from app.repositories.supporting import AuditLogRepository, ErrorQueueRepository
from app.services.lead_transition import LeadTransitionService


def enforce_opt_out(session: Session, row: LeadRecord, reason: str, actor: str) -> None:
    """Persist opt-out and cancel all not-yet-successful outbound actions atomically."""
    lead_id = UUID(row.id)
    row.opted_out = True
    status = LeadStatus(row.status)
    if status != LeadStatus.OPTED_OUT and can_transition(status, LeadStatus.OPTED_OUT):
        LeadTransitionService(session).transition(lead_id, LeadStatus.OPTED_OUT, reason, actor)

    pending = session.scalars(
        select(OutboundAction).where(
            OutboundAction.lead_id == str(lead_id),
            OutboundAction.status.in_(("PENDING", "FAILED")),
        )
    ).all()
    errors = ErrorQueueRepository(session)
    for action in pending:
        action.status = "SKIPPED"
        action.error = "opt-out blocks automated communication"
        errors.resolve_for_action(UUID(action.id), action.attempt_count)
        session.add(
            ActivityRecord(
                lead_id=str(lead_id),
                activity_type="OUTBOUND_ACTION",
                description="Pending action skipped after opt-out",
                actor=actor,
                metadata_json={
                    "action_id": action.id,
                    "action_type": action.action_type,
                    "status": "SKIPPED",
                    "reason": "opt_out",
                },
            )
        )
        AuditLogRepository(session).add(
            "outbound_action_opt_out",
            lead_id=lead_id,
            correlation_ref=action.idempotency_key,
            action="SKIPPED",
            metadata={
                "workflow_stage": "action_safety",
                "action_id": action.id,
                "action_type": action.action_type,
                "attempt_count": action.attempt_count,
                "outcome": "SKIPPED",
            },
        )

    AuditLogRepository(session).add(
        "opt_out",
        lead_id=lead_id,
        decision="AUTOMATION_BLOCKED",
        metadata={
            "workflow_stage": "safety",
            "reason": "opt_out",
            "previous_status": status.value,
        },
    )
