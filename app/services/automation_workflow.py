"""Capture-to-simulated-action workflow using the existing qualification/scoring services."""

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.domain.enums import LeadStatus, RouteType
from app.domain.models import ActionResult, Contact, Qualification, RoutingDecision
from app.repositories.database import session_scope
from app.repositories.lead_repository import SqlAlchemyLeadRepository
from app.repositories.models import ActivityRecord, LeadRecord, WebhookEvent
from app.services.action_orchestration import ActionOrchestrationService, BookingExecution
from app.services.lead_scoring import LeadScoringService
from app.services.message_templates import (
    clarification_message,
    cold_nurture_message,
    hot_invitation_message,
    warm_followup_message,
)
from app.services.qualification_workflow import (
    QualificationWorkflowService,
)
from app.services.routing import route_lead


@dataclass(frozen=True)
class WorkflowExecution:
    event_id: UUID
    lead_id: UUID | None
    qualification_outcome: str
    routing_decision: RoutingDecision | None = None
    action: ActionResult | None = None
    requires_human_review: bool = False


class LeadAutomationWorkflowService:
    """Connect qualification, deterministic scoring/routing, and local-only actions."""

    def __init__(
        self,
        session_factory: sessionmaker[Session],
        qualification_workflow: QualificationWorkflowService,
        *,
        scoring_service: LeadScoringService | None = None,
        action_service: ActionOrchestrationService | None = None,
    ):
        self.session_factory = session_factory
        self.qualification = qualification_workflow
        self.scoring = scoring_service or LeadScoringService(session_factory)
        self.actions = action_service or ActionOrchestrationService(session_factory)

    def process_event(self, event_id: UUID) -> WorkflowExecution:
        qualification_result = self.qualification.process_event(event_id)
        if qualification_result.lead_id is None:
            return WorkflowExecution(
                event_id,
                None,
                qualification_result.outcome,
                requires_human_review=qualification_result.human_review_required
                or qualification_result.outcome == "IDENTITY_CONFLICT",
            )

        lead_id = qualification_result.lead_id
        context = self._context(lead_id, event_id)
        if context is None:
            return WorkflowExecution(event_id, lead_id, "LEAD_NOT_FOUND")
        status, qualification, score, contact, event_status = context

        if status != LeadStatus.AWAITING_CLARIFICATION and score is None:
            self.scoring.score_event(event_id)
            context = self._context(lead_id, event_id)
            if context is None:
                return WorkflowExecution(event_id, lead_id, "LEAD_NOT_FOUND")
            status, qualification, score, contact, event_status = context

        decision = route_lead(
            lead_id,
            status,
            score,
            qualification,
            event_status=event_status,
            opted_out=self._is_opted_out(lead_id),
        )
        if decision.route == RouteType.PARK and self.actions.cold_nurture_enabled:
            decision = RoutingDecision(
                lead_id=lead_id,
                route=RouteType.NURTURE,
                reason="COLD lead selected for explicitly enabled simulated nurture",
                requires_human_review=False,
            )
        self.actions.record_decision(decision, event_id)
        if decision.requires_human_review or decision.route == RouteType.NO_ACTION:
            return WorkflowExecution(
                event_id,
                lead_id,
                qualification_result.outcome,
                decision,
                requires_human_review=decision.requires_human_review,
            )

        if status == LeadStatus.AWAITING_CLARIFICATION:
            questions = qualification_result.questions or self._pending_questions(lead_id)
            if not questions:
                return WorkflowExecution(
                    event_id,
                    lead_id,
                    "CLARIFICATION_QUESTIONS_MISSING",
                    decision,
                    requires_human_review=True,
                )
            action = self.actions.send_message(
                lead_id,
                event_id,
                clarification_message(questions),
                self.actions.recipient_for(contact),
            )
        elif decision.route == RouteType.BOOK_CONSULTATION:
            slots = self.actions.available_slots()
            if not slots:
                self.actions.record_decision(
                    RoutingDecision(
                        lead_id=lead_id,
                        route=RouteType.HUMAN_REVIEW,
                        reason="No simulated consultation slots are available",
                        requires_human_review=True,
                    ),
                    event_id,
                )
                return WorkflowExecution(
                    event_id,
                    lead_id,
                    qualification_result.outcome,
                    decision,
                    requires_human_review=True,
                )
            rendered = hot_invitation_message([(slot.isoformat(), slot) for slot in slots], contact)
            action = self.actions.send_message(
                lead_id,
                event_id,
                rendered,
                self.actions.recipient_for(contact),
                extra={"offered_slots": [slot.isoformat() for slot in slots]},
            )
        elif decision.route == RouteType.FOLLOW_UP:
            rendered = warm_followup_message(contact, qualification or Qualification())
            action = self.actions.send_message(
                lead_id, event_id, rendered, self.actions.recipient_for(contact)
            )
        elif decision.route == RouteType.NURTURE:
            action = self.actions.send_message(
                lead_id,
                event_id,
                cold_nurture_message(contact),
                self.actions.recipient_for(contact),
            )
        else:
            return WorkflowExecution(event_id, lead_id, qualification_result.outcome, decision)
        return WorkflowExecution(
            event_id,
            lead_id,
            qualification_result.outcome,
            decision,
            action,
            requires_human_review=action.status.value == "SKIPPED",
        )

    def handle_slot_selection(
        self, lead_id: UUID, slot: datetime, event_id: UUID | None = None
    ) -> BookingExecution:
        context = self._context(lead_id, event_id)
        contact = context[3] if context else None
        return self.actions.handle_slot_selection(lead_id, slot, contact, event_id)

    def _context(self, lead_id: UUID, event_id: UUID | None):
        with session_scope(self.session_factory) as session:
            row = session.get(LeadRecord, str(lead_id))
            if row is None:
                return None
            repo = SqlAlchemyLeadRepository(session)
            qualification = repo.get_qualification(lead_id)
            score = repo.get_score(lead_id)
            event = session.get(WebhookEvent, str(event_id)) if event_id else None
            event_status = event.processing_status if event else None
            contact = Contact(
                name=row.name,
                email=row.email,
                phone=row.phone,
                instagram_handle=row.instagram_handle,
            )
            return LeadStatus(row.status), qualification, score, contact, event_status

    def _is_opted_out(self, lead_id: UUID) -> bool:
        with session_scope(self.session_factory) as session:
            row = session.get(LeadRecord, str(lead_id))
            qualification = SqlAlchemyLeadRepository(session).get_qualification(lead_id)
            return bool(
                row and (row.opted_out or (qualification and qualification.opt_out_requested))
            )

    def _pending_questions(self, lead_id: UUID) -> tuple[str, ...]:
        with session_scope(self.session_factory) as session:
            activity = session.scalar(
                select(ActivityRecord)
                .where(
                    ActivityRecord.lead_id == str(lead_id),
                    ActivityRecord.activity_type == "CLARIFICATION_REQUESTED",
                )
                .order_by(ActivityRecord.created_at.desc())
            )
            if not activity:
                return ()
            return tuple((activity.metadata_json or {}).get("questions", ()))[:2]
