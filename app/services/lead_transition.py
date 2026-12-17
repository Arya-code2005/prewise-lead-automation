from uuid import UUID

from sqlalchemy import update
from sqlalchemy.orm import Session

from app.domain.enums import LeadStatus
from app.domain.state_machine import validate_transition
from app.repositories.models import ActivityRecord, LeadRecord


class LeadNotFoundError(LookupError):
    pass


class StaleTransitionError(RuntimeError):
    pass


class LeadTransitionService:
    """Uses the caller's transaction; status and activity commit or roll back together."""

    def __init__(self, session: Session):
        self.session = session

    def transition(self, lead_id: UUID, target: LeadStatus, reason: str, actor: str) -> bool:
        row = self.session.get(LeadRecord, str(lead_id))
        if row is None:
            raise LeadNotFoundError(f"Lead not found: {lead_id}")
        current = LeadStatus(row.status)
        target = LeadStatus(target)
        if current == target:
            return False
        validate_transition(current, target)
        result = self.session.execute(
            update(LeadRecord)
            .where(LeadRecord.id == str(lead_id), LeadRecord.status == current.value)
            .values(status=target.value)
        )
        if result.rowcount != 1:
            raise StaleTransitionError(f"Lead {lead_id} status changed concurrently")
        self.session.add(
            ActivityRecord(
                lead_id=str(lead_id),
                activity_type="STATUS_CHANGED",
                description=f"{current.value} -> {target.value}: {reason}",
                actor=actor,
                metadata_json={"from": current.value, "to": target.value, "reason": reason},
            )
        )
        self.session.flush()
        return True
