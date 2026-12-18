import json
from datetime import datetime, timezone
from uuid import UUID

import pytest

from app.adapters.llm.clients import FakeLLMClient
from app.capture.schemas import WebsitePayload
from app.capture.service import CaptureService
from app.domain.enums import ActionStatus, LeadStatus, RouteType, SensitiveCategory
from app.domain.models import Contact, Qualification
from app.repositories.database import (
    build_engine,
    create_session_factory,
    initialize_database,
    session_scope,
)
from app.repositories.lead_repository import SqlAlchemyLeadRepository
from app.repositories.models import ActivityRecord, LeadRecord, OutboundAction
from app.repositories.supporting import WebhookEventRepository
from app.services.action_orchestration import ActionOrchestrationService
from app.services.automation_workflow import LeadAutomationWorkflowService
from app.services.qualification_extraction import QualificationExtractionService
from app.services.qualification_workflow import QualificationWorkflowService
from app.services.retry_policy import RetryPolicy, RetrySettings
from app.services.routing import route_lead


@pytest.fixture
def workflow_db(tmp_path):
    engine = build_engine(f"sqlite:///{tmp_path / 'workflow.sqlite'}")
    initialize_database(engine)
    factory = create_session_factory(engine)
    yield factory
    engine.dispose()


def valid_hot_qualification(**updates):
    fields = {
        "need": "e-commerce website redesign",
        "budget_text": "25000 USD",
        "budget_amount": "25000",
        "currency": "USD",
        "timeline": "next month",
        "decision_maker": True,
        "company": "Synthetic Co",
        "consultation_requested": True,
        "evidence": [
            {"field_name": "need", "source_text": "Need e-commerce website redesign"},
            {"field_name": "budget", "source_text": "Budget 25000 USD"},
            {"field_name": "timeline", "source_text": "Next month"},
            {"field_name": "decision_maker", "source_text": "I decide"},
            {"field_name": "company", "source_text": "Synthetic Co"},
            {"field_name": "consultation", "source_text": "I want a consultation"},
        ],
    }
    fields.update(updates)
    return fields


def add_website_event(
    factory, message="Need e-commerce website redesign, budget 25000 USD, next month.", **contact
):
    payload = WebsitePayload(message=message, **contact)
    with session_scope(factory) as session:
        receipt = CaptureService(WebhookEventRepository(session)).capture_website(payload)
        return UUID(receipt.event_id)


def workflow(factory, reply, *, actions=None):
    extraction = QualificationExtractionService(FakeLLMClient(reply))
    qualification = QualificationWorkflowService(factory, extraction)
    return LeadAutomationWorkflowService(factory, qualification, action_service=actions)


def test_hot_workflow_booking_replay_and_confirmation_failure_are_distinct(workflow_db):
    event_id = add_website_event(workflow_db, email="hot@example.test", name="Mira")
    actions = ActionOrchestrationService(workflow_db)
    service = workflow(workflow_db, valid_hot_qualification(), actions=actions)

    first = service.process_event(event_id)
    replay = service.process_event(event_id)
    assert first.routing_decision.route == RouteType.BOOK_CONSULTATION
    assert first.action.status == ActionStatus.SUCCESS
    assert replay.action.idempotency_key == first.action.idempotency_key

    with workflow_db() as session:
        invitation = (
            session.query(OutboundAction).filter_by(action_type="MESSAGE_HOT_INVITATION").one()
        )
        offered = json.loads(invitation.message)["offered_slots"]
    slot = datetime.fromisoformat(offered[0])
    actions.retry_policy = RetryPolicy(
        RetrySettings(max_attempts=3, initial_delay_seconds=0, max_delay_seconds=0),
        sleep=lambda _delay: None,
    )
    actions.messaging_failure_mode = True
    booking = service.handle_slot_selection(first.lead_id, slot, event_id)
    repeated = service.handle_slot_selection(first.lead_id, slot, event_id)
    assert booking.outcome == "BOOKED_CONFIRMATION_FAILED"
    assert booking.booking.status == ActionStatus.SUCCESS
    assert booking.confirmation.status == ActionStatus.FAILED
    assert repeated.booking.idempotency_key == booking.booking.idempotency_key
    actions.messaging_failure_mode = False
    confirmation_retry = actions.retry_action(booking.confirmation.action_id)
    assert confirmation_retry.outcome == "RETRIED_SUCCESS"
    with workflow_db() as session:
        row = session.get(LeadRecord, str(first.lead_id))
        assert row.status == LeadStatus.BOOKED.value
        assert session.query(OutboundAction).filter_by(action_type="CALENDAR_BOOKING").count() == 1
        assert (
            session.query(OutboundAction)
            .filter_by(action_type="MESSAGE_BOOKING_CONFIRMATION", status="SUCCESS")
            .count()
            == 1
        )
        assert (
            session.query(ActivityRecord)
            .filter_by(lead_id=str(first.lead_id), activity_type="CONSULTATION_BOOKED")
            .count()
            == 1
        )
    optout_event = add_website_event(workflow_db, "STOP", email="hot@example.test", name="Mira")
    opted_out = service.process_event(optout_event)
    assert opted_out.action is None
    optout_replay = service.process_event(optout_event)
    assert optout_replay.qualification_outcome == "DUPLICATE_EVENT"
    assert optout_replay.action is None
    with workflow_db() as session:
        row = session.get(LeadRecord, str(first.lead_id))
        assert row.status == LeadStatus.OPTED_OUT.value and row.opted_out
        assert row.qualification is not None and row.numeric_score == 10
        assert (
            session.query(OutboundAction)
            .filter_by(lead_id=str(first.lead_id), action_type="CALENDAR_BOOKING", status="SUCCESS")
            .count()
            == 1
        )
        assert (
            session.query(ActivityRecord)
            .filter_by(lead_id=str(first.lead_id), activity_type="OPT_OUT_REQUESTED")
            .count()
            == 1
        )
        assert (
            session.query(OutboundAction)
            .filter_by(
                lead_id=str(first.lead_id),
                action_type="MESSAGE_BOOKING_CONFIRMATION",
                status="SUCCESS",
            )
            .count()
            == 1
        )


def test_optout_cancels_failed_booking_confirmation_but_preserves_booking(workflow_db):
    event_id = add_website_event(workflow_db, email="booked-optout@example.test", name="Mira")
    actions = ActionOrchestrationService(workflow_db)
    actions.retry_policy = RetryPolicy(
        RetrySettings(max_attempts=1, initial_delay_seconds=0, max_delay_seconds=0),
        sleep=lambda _delay: None,
    )
    service = workflow(workflow_db, valid_hot_qualification(), actions=actions)
    first = service.process_event(event_id)
    with workflow_db() as session:
        invitation = (
            session.query(OutboundAction).filter_by(action_type="MESSAGE_HOT_INVITATION").one()
        )
        offered_slot = datetime.fromisoformat(json.loads(invitation.message)["offered_slots"][0])

    actions.messaging_failure_mode = True
    booking = service.handle_slot_selection(first.lead_id, offered_slot, event_id)
    assert booking.booking.status == ActionStatus.SUCCESS
    assert booking.confirmation.status == ActionStatus.FAILED

    optout_event = add_website_event(
        workflow_db,
        "Please don't message me again.",
        email="booked-optout@example.test",
        name="Mira",
    )
    optout = service.process_event(optout_event)
    actions.messaging_failure_mode = False
    retry = actions.retry_action(booking.confirmation.action_id)

    assert optout.qualification_outcome == "OPT_OUT"
    assert retry.outcome == "ERROR_ALREADY_RESOLVED"
    with workflow_db() as session:
        lead = session.get(LeadRecord, str(first.lead_id))
        booking_action = (
            session.query(OutboundAction)
            .filter_by(lead_id=str(first.lead_id), action_type="CALENDAR_BOOKING")
            .one()
        )
        confirmation_action = session.get(OutboundAction, str(booking.confirmation.action_id))
        assert lead.status == LeadStatus.OPTED_OUT.value and lead.opted_out
        assert booking_action.status == ActionStatus.SUCCESS.value
        assert confirmation_action.status == ActionStatus.SKIPPED.value
        assert lead.qualification is not None and lead.numeric_score == 10


def test_workflow_delivers_clarification_once_and_warm_followup_once(workflow_db):
    event = add_website_event(workflow_db, "I may need a site.", email="clarify@example.test")
    clarification = workflow(workflow_db, {"need": "website"})
    result = clarification.process_event(event)
    assert result.qualification_outcome == "CLARIFICATION_REQUIRED"
    first_action = result.action
    replay_action = clarification.process_event(event).action
    assert first_action.status == ActionStatus.SUCCESS
    assert replay_action.idempotency_key == first_action.idempotency_key

    warm_reply = valid_hot_qualification(
        need="website service",
        budget_amount=None,
        budget_text="small budget",
        timeline="next year",
        urgency="LONG_TERM",
        consultation_requested=False,
        company=None,
        evidence=[
            {"field_name": "need", "source_text": "Need website service"},
            {"field_name": "budget", "source_text": "small budget"},
            {"field_name": "timeline", "source_text": "next year"},
            {"field_name": "decision_maker", "source_text": "I decide"},
        ],
    )
    warm_event = add_website_event(
        workflow_db,
        "Need a website service, small budget, next year.",
        email="warm@example.test",
    )
    warm = workflow(workflow_db, warm_reply)
    warm_first = warm.process_event(warm_event)
    warm_replay = warm.process_event(warm_event)
    assert warm_first.routing_decision.route == RouteType.FOLLOW_UP
    assert warm_first.action.status == ActionStatus.SUCCESS
    assert warm_replay.action.idempotency_key == warm_first.action.idempotency_key
    assert "website service" in warm_first.action.message


def test_cold_human_and_identity_conflict_paths_do_not_send_outbound(workflow_db):
    cold_event = add_website_event(workflow_db, "Job application, no budget, next year.")
    cold = workflow(
        workflow_db,
        valid_hot_qualification(
            need="job application",
            budget_text="no budget",
            budget_amount=None,
            timeline="next year",
            urgency="LONG_TERM",
            decision_maker=False,
            consultation_requested=False,
            evidence=[
                {"field_name": "need", "source_text": "job application"},
                {"field_name": "timeline", "source_text": "next year"},
            ],
        ),
    )
    cold_result = cold.process_event(cold_event)
    assert cold_result.routing_decision.route == RouteType.PARK
    assert cold_result.action is None

    sensitive_event = add_website_event(workflow_db, "Need redesign; this is a legal threat.")
    sensitive = workflow(
        workflow_db, valid_hot_qualification(sensitive_category=SensitiveCategory.LEGAL_THREAT)
    ).process_event(sensitive_event)
    assert sensitive.routing_decision.route == RouteType.HUMAN_REVIEW
    assert sensitive.action is None

    conflict = route_lead(
        UUID("00000000-0000-0000-0000-000000000001"),
        LeadStatus.SCORED,
        None,
        None,
        event_status="IDENTITY_CONFLICT",
    )
    assert conflict.route == RouteType.HUMAN_REVIEW


def test_message_cap_and_optout_are_checked_before_simulated_delivery(workflow_db):
    lead_id = add_lead_for_actions(workflow_db)
    with session_scope(workflow_db) as session:
        repo = SqlAlchemyLeadRepository(session)
        repo.record_activity(
            lead_id, {"activity_type": "CAPTURED", "description": "test", "metadata": {}}
        )
        row = session.get(LeadRecord, str(lead_id))
        row.opted_out = True
    actions = ActionOrchestrationService(workflow_db, max_messages_per_lead=0)
    from app.services.message_templates import warm_followup_message

    outcome = actions.send_message(
        lead_id,
        None,
        warm_followup_message(Contact(name="Synthetic"), Qualification()),
        "email:opted-out@example.test",
    )
    assert outcome.status == ActionStatus.SKIPPED
    with workflow_db() as session:
        assert session.get(LeadRecord, str(lead_id)).status == LeadStatus.OPTED_OUT.value
        assert session.query(OutboundAction).filter_by(status="SUCCESS").count() == 0


def test_failed_followup_does_not_advance_status_and_cap_records_review(workflow_db):
    event = add_website_event(
        workflow_db, "Need a website service next year.", email="fail@example.test"
    )
    warm_reply = valid_hot_qualification(
        need="website service",
        budget_amount=None,
        budget_text="small budget",
        timeline="next year",
        urgency="LONG_TERM",
        consultation_requested=False,
        company=None,
        evidence=[
            {"field_name": "need", "source_text": "Need website service"},
            {"field_name": "budget", "source_text": "small budget"},
            {"field_name": "timeline", "source_text": "next year"},
            {"field_name": "decision_maker", "source_text": "I decide"},
        ],
    )
    failed_actions = ActionOrchestrationService(workflow_db, messaging_failure_mode=True)
    failed = workflow(
        workflow_db,
        warm_reply,
        actions=failed_actions,
    ).process_event(event)
    assert failed.action.status == ActionStatus.FAILED
    with workflow_db() as session:
        assert session.get(LeadRecord, str(failed.lead_id)).status == LeadStatus.SCORED.value

    capped_id = add_lead_for_actions(workflow_db)
    capped_actions = ActionOrchestrationService(workflow_db, max_messages_per_lead=0)
    from app.services.message_templates import warm_followup_message

    capped = capped_actions.send_message(
        capped_id,
        None,
        warm_followup_message(Contact(), Qualification()),
        "email:capped@example.test",
    )
    assert capped.status == ActionStatus.SKIPPED
    with workflow_db() as session:
        assert session.get(LeadRecord, str(capped_id)).status == LeadStatus.HANDED_OVER.value
        assert (
            session.query(ActivityRecord)
            .filter_by(lead_id=str(capped_id), activity_type="STATUS_CHANGED")
            .count()
            == 1
        )


def test_booking_requires_an_offered_explicit_slot_and_rejects_other_leads(workflow_db):
    first_event = add_website_event(workflow_db, email="first@example.test")
    service = workflow(workflow_db, valid_hot_qualification())
    first = service.process_event(first_event)
    with workflow_db() as session:
        invitation = (
            session.query(OutboundAction).filter_by(action_type="MESSAGE_HOT_INVITATION").one()
        )
        offered = json.loads(invitation.message)["offered_slots"]
    selected = datetime.fromisoformat(offered[0])
    second_id = add_lead_for_actions(workflow_db)
    with session_scope(workflow_db) as session:
        second = session.get(LeadRecord, str(second_id))
        second.classification = "HOT"
        second.numeric_score = 9
        second.score_reason = "synthetic setup"
        second.confidence = 0.9
        second.score_signals = []
        second.rubric_version = "v1"
        second.qualification = valid_hot_qualification()
    no_booking = service.actions.handle_slot_selection(
        first.lead_id, datetime(2028, 1, 1, tzinfo=timezone.utc), Contact(), first_event
    )
    assert no_booking.outcome == "SLOT_NOT_OFFERED"
    with workflow_db() as session:
        assert session.query(OutboundAction).filter_by(action_type="CALENDAR_BOOKING").count() == 0
    assert (
        service.actions.handle_slot_selection(
            first.lead_id, selected, Contact(), first_event
        ).outcome
        == "BOOKED"
    )
    with session_scope(workflow_db) as session:
        session.add(
            OutboundAction(
                id="synthetic-second-invitation",
                lead_id=str(second_id),
                action_type="MESSAGE_HOT_INVITATION",
                status="SUCCESS",
                idempotency_key=f"message:invitation:{second_id}",
                message=json.dumps({"offered_slots": [selected.isoformat()]}),
                created_at=datetime.now(timezone.utc),
            )
        )
    conflict = service.actions.handle_slot_selection(second_id, selected, Contact())
    assert conflict.outcome == "SLOT_UNAVAILABLE"


def test_optout_during_durable_reservation_recheck_blocks_adapter(workflow_db, monkeypatch):
    lead_id = add_lead_for_actions(workflow_db)
    actions = ActionOrchestrationService(workflow_db)
    original = actions._action_block_reason
    calls = 0

    def optout_before_execution(session, row, kind, event_id):
        nonlocal calls
        calls += 1
        if calls == 2:
            row.opted_out = True
        return original(session, row, kind, event_id)

    monkeypatch.setattr(actions, "_action_block_reason", optout_before_execution)
    from app.services.message_templates import warm_followup_message

    result = actions.send_message(
        lead_id,
        None,
        warm_followup_message(Contact(), Qualification()),
        "email:race-optout@example.test",
    )
    assert result.status == ActionStatus.SKIPPED
    assert calls == 2
    with workflow_db() as session:
        row = session.get(LeadRecord, str(lead_id))
        assert row.opted_out is True
        assert row.status == LeadStatus.OPTED_OUT.value
        assert session.query(OutboundAction).filter_by(status="SUCCESS").count() == 0


def add_lead_for_actions(factory):
    from uuid import uuid4

    from app.domain.enums import LeadSource
    from app.domain.models import NormalizedLead

    lead = NormalizedLead(
        lead_id=uuid4(),
        source=LeadSource.WEBSITE,
        received_at=datetime.now(timezone.utc),
        message="Synthetic lead",
    )
    with session_scope(factory) as session:
        SqlAlchemyLeadRepository(session).create(lead)
        session.get(LeadRecord, str(lead.lead_id)).status = LeadStatus.SCORED.value
    return lead.lead_id
