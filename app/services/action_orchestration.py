"""Durable local action reservations, simulated delivery and simulated booking."""

import json
import os
from dataclasses import dataclass
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from app.adapters.calendar.simulated import SimulatedCalendarClient
from app.adapters.messaging.simulated import SimulatedMessagingClient
from app.domain.enums import ActionStatus, LeadStatus, RouteType
from app.domain.models import ActionResult, Contact, RoutingDecision
from app.domain.state_machine import can_transition
from app.repositories.action_ledger import ActionLedgerRepository, action_result_from_record
from app.repositories.database import session_scope
from app.repositories.lead_repository import SqlAlchemyLeadRepository
from app.repositories.models import ActivityRecord, LeadRecord, OutboundAction, WebhookEvent
from app.services.lead_transition import LeadTransitionService
from app.services.message_templates import RenderedMessage
from app.services.routing import route_lead

_MESSAGE_TYPES = {
    "clarification": "MESSAGE_CLARIFICATION",
    "hot_invitation": "MESSAGE_HOT_INVITATION",
    "warm_followup": "MESSAGE_WARM_FOLLOWUP",
    "cold_nurture": "MESSAGE_COLD_NURTURE",
    "consultation_confirmation": "MESSAGE_BOOKING_CONFIRMATION",
}
_MESSAGE_ROUTES = {
    "clarification": RouteType.FOLLOW_UP,
    "hot_invitation": RouteType.BOOK_CONSULTATION,
    "warm_followup": RouteType.FOLLOW_UP,
    "cold_nurture": RouteType.NURTURE,
    "consultation_confirmation": RouteType.BOOK_CONSULTATION,
}


@dataclass(frozen=True)
class BookingExecution:
    outcome: str
    booking: ActionResult | None = None
    confirmation: ActionResult | None = None
    requires_human_review: bool = False


class ActionOrchestrationService:
    """Run short DB transactions around synchronous simulated adapters."""

    def __init__(
        self,
        session_factory: sessionmaker[Session],
        *,
        messaging_failure_mode: bool = False,
        calendar_client: SimulatedCalendarClient | None = None,
        max_messages_per_lead: int | None = None,
        cold_nurture_enabled: bool = False,
    ):
        self.session_factory = session_factory
        self.messaging_failure_mode = messaging_failure_mode
        self.calendar = calendar_client or SimulatedCalendarClient()
        self.max_messages_per_lead = max(
            0,
            max_messages_per_lead
            if max_messages_per_lead is not None
            else int(os.getenv("MAX_AUTOMATED_MESSAGES_PER_LEAD", "3")),
        )
        self.cold_nurture_enabled = cold_nurture_enabled

    def record_decision(self, decision: RoutingDecision, event_id: UUID | None = None) -> None:
        with session_scope(self.session_factory) as session:
            row = session.get(LeadRecord, str(decision.lead_id))
            if row is None:
                return
            if event_id:
                prior = session.scalars(
                    select(ActivityRecord).where(
                        ActivityRecord.lead_id == str(decision.lead_id),
                        ActivityRecord.activity_type == "ROUTING_DECISION",
                    )
                ).all()
                if any(
                    (item.metadata_json or {}).get("event_id") == str(event_id)
                    and (item.metadata_json or {}).get("route") == decision.route.value
                    for item in prior
                ):
                    return
            SqlAlchemyLeadRepository(session).record_activity(
                decision.lead_id,
                {
                    "activity_type": "ROUTING_DECISION",
                    "description": decision.reason,
                    "actor": "routing_service",
                    "metadata": {
                        "route": decision.route.value,
                        "reason": decision.reason,
                        "requires_human_review": decision.requires_human_review,
                        "event_id": str(event_id) if event_id else None,
                    },
                },
            )
            if decision.requires_human_review:
                self._handover_if_allowed(session, row, decision.reason)

    def available_slots(self) -> list[datetime]:
        slots = self.calendar.available_slots(
            datetime(2026, 1, 1, tzinfo=timezone.utc),
            datetime(2100, 1, 1, tzinfo=timezone.utc),
        )
        with session_scope(self.session_factory) as session:
            reservations = session.scalars(
                select(OutboundAction).where(
                    OutboundAction.action_type == "CALENDAR_BOOKING",
                    OutboundAction.status.in_(("PENDING", "SUCCESS")),
                )
            ).all()
            reserved_slots = set()
            for row in reservations:
                try:
                    reserved_slots.add(json.loads(row.message or "{}")["slot"])
                except (json.JSONDecodeError, KeyError, TypeError):
                    continue
        return [slot for slot in slots if slot.isoformat() not in reserved_slots]

    def send_message(
        self,
        lead_id: UUID,
        event_id: UUID | None,
        rendered: RenderedMessage,
        recipient: str | None,
        *,
        extra: dict | None = None,
    ) -> ActionResult:
        message_type = _MESSAGE_TYPES[rendered.kind]
        route_type = _MESSAGE_ROUTES[rendered.kind]
        scope = str(event_id) if event_id else "workflow"
        idempotency_key = f"message:{rendered.version}:{rendered.kind}:{lead_id}:{scope}"
        existing = self._existing_action(idempotency_key)
        if existing:
            return action_result_from_record(existing)

        payload = {
            "content": rendered.content,
            "recipient": recipient,
            "template_version": rendered.version,
            **(extra or {}),
        }
        if not recipient:
            return self._skip_message(
                lead_id, message_type, idempotency_key, "No supported recipient"
            )
        with session_scope(self.session_factory) as session:
            row = session.get(LeadRecord, str(lead_id))
            reason = self._action_block_reason(session, row, rendered.kind, event_id)
            ledger = ActionLedgerRepository(session)
            if reason:
                action, _ = ledger.reserve(
                    lead_id, message_type, idempotency_key, None, status="SKIPPED"
                )
                action.error = reason
                self._record_action_activity(session, lead_id, action, reason)
                if "opt-out" in reason.lower():
                    self._mark_opted_out(session, row, reason)
                else:
                    self._handover_if_allowed(session, row, reason)
                return action_result_from_record(action)
            if ledger.message_count(lead_id) >= self.max_messages_per_lead:
                action, _ = ledger.reserve(
                    lead_id, message_type, idempotency_key, None, status="SKIPPED"
                )
                action.error = "automated message cap reached"
                self._record_action_activity(session, lead_id, action, action.error)
                self._handover_if_allowed(session, row, action.error)
                return action_result_from_record(action)
            stored_payload = json.dumps(payload, sort_keys=True, ensure_ascii=False)
            try:
                with session.begin_nested():
                    action, created = ledger.reserve(
                        lead_id, message_type, idempotency_key, stored_payload
                    )
            except IntegrityError:
                created = False
                action = None
        if not created:
            record = self._existing_action(idempotency_key)
            if record is not None:
                return action_result_from_record(record)
            raise RuntimeError("Action reservation conflict could not be resolved")

        # The durable reservation is committed; re-read safety immediately before adapter call.
        with session_scope(self.session_factory) as session:
            row = session.get(LeadRecord, str(lead_id))
            reason = self._action_block_reason(session, row, rendered.kind, event_id)
            reserved = ActionLedgerRepository(session).get(idempotency_key)
            if reason:
                ActionLedgerRepository(session).update_result(
                    reserved, status="SKIPPED", error=reason
                )
                self._record_action_activity(session, lead_id, reserved, reason)
                if "opt-out" in reason.lower():
                    self._mark_opted_out(session, row, reason)
                else:
                    self._handover_if_allowed(session, row, reason)
                return action_result_from_record(reserved)

        adapter = SimulatedMessagingClient(
            lead_id,
            failure_mode=self.messaging_failure_mode,
            action_type=route_type,
        )
        result = adapter.send(rendered.content, recipient, idempotency_key)
        with session_scope(self.session_factory) as session:
            ledger = ActionLedgerRepository(session)
            reserved = ledger.get(idempotency_key)
            ledger.update_result(
                reserved,
                status=result.status.value,
                external_reference=result.external_reference,
                error=result.error,
            )
            self._record_action_activity(session, lead_id, reserved, result.status.value)
            row = session.get(LeadRecord, str(lead_id))
            if result.status == ActionStatus.SUCCESS and rendered.kind == "warm_followup":
                if row and row.status == LeadStatus.SCORED.value:
                    LeadTransitionService(session).transition(
                        lead_id,
                        LeadStatus.FOLLOW_UP_SENT,
                        "Simulated WARM follow-up delivered",
                        "action_orchestrator",
                    )
            result = action_result_from_record(reserved)
        return result

    def handle_slot_selection(
        self, lead_id: UUID, slot: datetime, contact: Contact | None, event_id: UUID | None = None
    ) -> BookingExecution:
        if slot.tzinfo is None or slot.utcoffset() is None:
            return BookingExecution("INVALID_SLOT")
        slot = slot.astimezone(timezone.utc)
        slot_key = f"calendar-slot:{slot.isoformat()}"
        with session_scope(self.session_factory) as session:
            row = session.get(LeadRecord, str(lead_id))
            if row is None:
                return BookingExecution("LEAD_NOT_FOUND")
            qualification = SqlAlchemyLeadRepository(session).get_qualification(lead_id)
            score = SqlAlchemyLeadRepository(session).get_score(lead_id)
            existing = ActionLedgerRepository(session).get(slot_key)
            same_lead_booking = ActionLedgerRepository(session).booking_for_lead(lead_id)
            if existing and existing.lead_id != str(lead_id):
                self._record_booking_rejection(
                    session, lead_id, "Selected slot is already reserved"
                )
                return BookingExecution("SLOT_UNAVAILABLE")
            is_replay = existing is not None and existing.status == "SUCCESS"
            status = LeadStatus(row.status)
            if is_replay and same_lead_booking and same_lead_booking.id == existing.id:
                booking = action_result_from_record(existing)
            else:
                route = route_lead(
                    lead_id,
                    status,
                    score,
                    qualification,
                    opted_out=row.opted_out,
                )
                if route.route != RouteType.BOOK_CONSULTATION:
                    self._record_booking_rejection(session, lead_id, route.reason)
                    return BookingExecution(
                        "BOOKING_NOT_ALLOWED", requires_human_review=route.requires_human_review
                    )
                if same_lead_booking is not None:
                    self._record_booking_rejection(session, lead_id, "Lead already has a booking")
                    return BookingExecution("ALREADY_BOOKED")
                if not self._slot_was_offered(session, lead_id, slot):
                    self._record_booking_rejection(
                        session, lead_id, "Slot was not offered to this lead"
                    )
                    return BookingExecution("SLOT_NOT_OFFERED")
                ledger = ActionLedgerRepository(session)
                if ledger.message_count(lead_id) + 1 > self.max_messages_per_lead:
                    self._record_booking_rejection(
                        session, lead_id, "Message cap prevents the required booking confirmation"
                    )
                    self._handover_if_allowed(
                        session, row, "Message cap prevents necessary booking confirmation"
                    )
                    return BookingExecution("MESSAGE_CAP_REACHED", requires_human_review=True)
                if existing:
                    self._record_booking_rejection(
                        session, lead_id, "Booking reservation already exists"
                    )
                    return BookingExecution("BOOKING_ALREADY_ATTEMPTED")
                try:
                    with session.begin_nested():
                        action, _ = ledger.reserve(
                            lead_id,
                            "CALENDAR_BOOKING",
                            slot_key,
                            json.dumps({"slot": slot.isoformat()}, sort_keys=True),
                        )
                except IntegrityError:
                    conflict = ledger.get(slot_key)
                    if conflict and conflict.lead_id != str(lead_id):
                        return BookingExecution("SLOT_UNAVAILABLE")
                    if conflict and conflict.status == "SUCCESS":
                        return BookingExecution(
                            "ALREADY_BOOKED", booking=action_result_from_record(conflict)
                        )
                    if conflict:
                        return BookingExecution("BOOKING_ALREADY_ATTEMPTED")
                    raise
                booking_id = action.id
                booking = None

        if booking is None:
            # Reservation is durable; do not hold a database write transaction during simulation.
            with session_scope(self.session_factory) as session:
                row = session.get(LeadRecord, str(lead_id))
                reason = self._booking_block_reason(session, row, event_id)
                reserved = session.get(OutboundAction, booking_id)
                if reason:
                    ActionLedgerRepository(session).update_result(
                        reserved, status="SKIPPED", error=reason
                    )
                    self._record_action_activity(session, lead_id, reserved, reason)
                    if "opt-out" in reason.lower():
                        self._mark_opted_out(session, row, reason)
                    else:
                        self._handover_if_allowed(session, row, reason)
                    return BookingExecution("BOOKING_BLOCKED", requires_human_review=True)
            result = self.calendar.book(lead_id, slot, slot_key)
            with session_scope(self.session_factory) as session:
                reserved = session.get(OutboundAction, booking_id)
                ActionLedgerRepository(session).update_result(
                    reserved,
                    status=result.status.value,
                    external_reference=result.external_reference,
                    error=result.error,
                )
                self._record_action_activity(session, lead_id, reserved, result.status.value)
                result = action_result_from_record(reserved)
                if result.status == ActionStatus.SUCCESS:
                    LeadTransitionService(session).transition(
                        lead_id,
                        LeadStatus.BOOKED,
                        "Customer selected an available simulated consultation slot",
                        "action_orchestrator",
                    )
                    session.add(
                        ActivityRecord(
                            lead_id=str(lead_id),
                            activity_type="CONSULTATION_BOOKED",
                            description="Simulated consultation booking persisted",
                            actor="action_orchestrator",
                            metadata_json={
                                "slot": slot.isoformat(),
                                "booking_reference": result.external_reference,
                                "meeting_provider": "SIMULATED_TEAMS",
                            },
                        )
                    )
            booking = result
            if result.status != ActionStatus.SUCCESS:
                return BookingExecution("BOOKING_FAILED", booking=booking)

        meeting_reference = booking.external_reference or "SIM-TEAMS-demo"
        from app.services.message_templates import consultation_confirmation_message

        rendered = consultation_confirmation_message(
            contact, slot, f"SIM-TEAMS-{meeting_reference}"
        )
        confirmation = self.send_message(
            lead_id,
            event_id,
            rendered,
            self.recipient_for(contact),
            extra={"booking_reference": meeting_reference},
        )
        outcome = (
            "BOOKED_CONFIRMATION_FAILED" if confirmation.status == ActionStatus.FAILED else "BOOKED"
        )
        return BookingExecution(
            outcome,
            booking=booking,
            confirmation=confirmation,
            requires_human_review=confirmation.status == ActionStatus.SKIPPED,
        )

    @staticmethod
    def recipient_for(contact: Contact | None) -> str | None:
        if contact is None:
            return None
        if contact.instagram_handle and contact.instagram_handle.strip():
            return f"instagram:{contact.instagram_handle.strip()}"
        if contact.email and contact.email.strip():
            return f"email:{contact.email.strip()}"
        if contact.phone and contact.phone.strip():
            return f"sms:{contact.phone.strip()}"
        return None

    def _action_block_reason(
        self, session: Session, row: LeadRecord | None, kind: str, event_id: UUID | None
    ) -> str | None:
        if row is None:
            return "Lead not found"
        status = LeadStatus(row.status)
        if row.opted_out or status == LeadStatus.OPTED_OUT:
            return "Opt-out blocks all outbound actions"
        if status in {LeadStatus.CLOSED, LeadStatus.HANDED_OVER}:
            return "Protected lead status blocks outbound actions"
        if status == LeadStatus.BOOKED and kind != "consultation_confirmation":
            return "Booked lead blocks further automated outreach"
        if kind == "clarification" and status != LeadStatus.AWAITING_CLARIFICATION:
            return "Lead is no longer awaiting clarification"
        if kind in {"warm_followup", "hot_invitation", "cold_nurture"} and status not in {
            LeadStatus.SCORED,
            LeadStatus.FOLLOW_UP_SENT,
        }:
            return "Lead is not eligible for this outreach"
        if event_id:
            event = session.get(WebhookEvent, str(event_id))
            if event is None:
                return "Source event not found"
            if event.processing_status == "IDENTITY_CONFLICT":
                return "Identity conflict blocks outbound actions"
        qualification = SqlAlchemyLeadRepository(session).get_qualification(UUID(row.id))
        if qualification and qualification.opt_out_requested:
            return "Opt-out blocks all outbound actions"
        if qualification and (
            qualification.injection_suspected or qualification.sensitive_category.value != "NONE"
        ):
            return "Qualification safety flags block outbound actions"
        score = SqlAlchemyLeadRepository(session).get_score(UUID(row.id))
        if score and score.confidence <= 0.65:
            return "Low confidence requires human review"
        return None

    def _booking_block_reason(
        self, session: Session, row: LeadRecord | None, event_id: UUID | None
    ) -> str | None:
        if row is None:
            return "Lead not found"
        if row.opted_out or row.status == LeadStatus.OPTED_OUT.value:
            return "Opt-out blocks simulated booking"
        if row.status != LeadStatus.SCORED.value:
            return "Lead is no longer eligible to book"
        if event_id:
            event = session.get(WebhookEvent, str(event_id))
            if event is None or event.processing_status == "IDENTITY_CONFLICT":
                return "Source event is not eligible"
        q = SqlAlchemyLeadRepository(session).get_qualification(UUID(row.id))
        score = SqlAlchemyLeadRepository(session).get_score(UUID(row.id))
        if q and (
            q.opt_out_requested or q.injection_suspected or q.sensitive_category.value != "NONE"
        ):
            return "Qualification safety flags block booking"
        if score is None or score.score.value != "HOT" or score.confidence <= 0.65:
            return "Lead is not HOT and sufficiently confident"
        return None

    def _skip_message(
        self,
        lead_id: UUID,
        action_type: str,
        key: str,
        reason: str,
    ) -> ActionResult:
        with session_scope(self.session_factory) as session:
            row, _ = ActionLedgerRepository(session).reserve(
                lead_id, action_type, key, None, status="SKIPPED"
            )
            row.error = reason
            self._record_action_activity(session, lead_id, row, reason)
            self._handover_if_allowed(session, session.get(LeadRecord, str(lead_id)), reason)
            return action_result_from_record(row)

    def _existing_action(self, key: str) -> OutboundAction | None:
        with session_scope(self.session_factory) as session:
            return ActionLedgerRepository(session).get(key)

    @staticmethod
    def _record_action_activity(
        session: Session, lead_id: UUID, action: OutboundAction, result: str
    ) -> None:
        session.add(
            ActivityRecord(
                lead_id=str(lead_id),
                activity_type="OUTBOUND_ACTION",
                description=f"{action.action_type}: {result}",
                actor="action_orchestrator",
                metadata_json={
                    "action_id": action.id,
                    "action_type": action.action_type,
                    "idempotency_key": action.idempotency_key,
                    "status": action.status,
                    "external_reference": action.external_reference,
                    "error": action.error,
                },
            )
        )

    @staticmethod
    def _handover_if_allowed(session: Session, row: LeadRecord | None, reason: str) -> None:
        if row is None:
            return
        status = LeadStatus(row.status)
        if row.opted_out or status == LeadStatus.OPTED_OUT:
            return
        if status not in {
            LeadStatus.HANDED_OVER,
            LeadStatus.CLOSED,
            LeadStatus.OPTED_OUT,
        } and can_transition(status, LeadStatus.HANDED_OVER):
            LeadTransitionService(session).transition(
                UUID(row.id), LeadStatus.HANDED_OVER, reason, "action_orchestrator"
            )

    @staticmethod
    def _mark_opted_out(session: Session, row: LeadRecord | None, reason: str) -> None:
        if row is None:
            return
        row.opted_out = True
        status = LeadStatus(row.status)
        if status != LeadStatus.OPTED_OUT and can_transition(status, LeadStatus.OPTED_OUT):
            LeadTransitionService(session).transition(
                UUID(row.id), LeadStatus.OPTED_OUT, reason, "action_orchestrator"
            )

    @staticmethod
    def _slot_was_offered(session: Session, lead_id: UUID, slot: datetime) -> bool:
        rows = session.scalars(
            select(OutboundAction)
            .where(
                OutboundAction.lead_id == str(lead_id),
                OutboundAction.action_type == "MESSAGE_HOT_INVITATION",
                OutboundAction.status == "SUCCESS",
            )
            .order_by(OutboundAction.created_at.desc())
        ).all()
        for row in rows:
            try:
                payload = json.loads(row.message or "{}")
            except json.JSONDecodeError:
                continue
            if slot.isoformat() in payload.get("offered_slots", []):
                return True
        return False

    @staticmethod
    def _record_booking_rejection(session: Session, lead_id: UUID, reason: str) -> None:
        SqlAlchemyLeadRepository(session).record_activity(
            lead_id,
            {
                "activity_type": "BOOKING_REJECTED",
                "description": reason,
                "actor": "action_orchestrator",
                "metadata": {"reason": reason},
            },
        )
