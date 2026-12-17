from datetime import datetime, timezone
from uuid import UUID, uuid4

import pytest

from app.domain.enums import ActionStatus, LeadScore, LeadSource, LeadStatus
from app.domain.models import Contact, NormalizedLead, Qualification
from app.repositories.database import (
    build_engine,
    create_session_factory,
    initialize_database,
    session_scope,
)
from app.repositories.lead_repository import SqlAlchemyLeadRepository
from app.repositories.models import ErrorQueueRecord, LeadRecord, OutboundAction
from app.services.action_orchestration import ActionOrchestrationService
from app.services.message_templates import warm_followup_message
from app.services.retry_policy import RetryPolicy, RetrySettings


@pytest.fixture
def recovery_db(tmp_path):
    engine = build_engine(f"sqlite:///{tmp_path / 'recovery.sqlite'}")
    initialize_database(engine)
    factory = create_session_factory(engine)
    yield factory
    engine.dispose()


def add_scored_lead(factory):
    email = f"riley-{uuid4().hex[:8]}@example.test"
    lead = NormalizedLead(
        lead_id=uuid4(),
        source=LeadSource.WEBSITE,
        received_at=datetime.now(timezone.utc),
        message="Synthetic website inquiry",
        contact=Contact(name="Riley Example", email=email),
    )
    with session_scope(factory) as session:
        SqlAlchemyLeadRepository(session).create(lead)
        row = session.get(LeadRecord, str(lead.lead_id))
        row.status = LeadStatus.SCORED.value
        row.classification = LeadScore.WARM.value
        row.numeric_score = 5
        row.score_reason = "synthetic"
        row.confidence = 0.9
        row.score_signals = []
        row.rubric_version = "v1"
        SqlAlchemyLeadRepository(session).save_qualification(
            lead.lead_id, Qualification(need="website redesign")
        )
    return lead.lead_id


def setup_failure(factory, *, max_attempts=3, cap=3):
    lead_id = add_scored_lead(factory)
    policy = RetryPolicy(
        RetrySettings(max_attempts=max_attempts, initial_delay_seconds=0, max_delay_seconds=0),
        sleep=lambda _delay: None,
    )
    service = ActionOrchestrationService(
        factory,
        messaging_failure_mode=True,
        max_messages_per_lead=cap,
        retry_policy=policy,
    )
    result = service.send_message(
        lead_id,
        None,
        warm_followup_message(
            Contact(name="Riley Example"), Qualification(need="website redesign")
        ),
        "email:riley@example.test",
    )
    assert result.status == ActionStatus.FAILED
    return lead_id, service, result


def test_failed_action_retry_reuses_idempotency_and_resolves_error(recovery_db):
    lead_id, service, failed = setup_failure(recovery_db)
    service.messaging_failure_mode = False
    recovered = service.retry_action(failed.action_id)
    assert recovered.outcome == "RETRIED_SUCCESS"
    assert recovered.action.action_id == failed.action_id
    assert recovered.action.idempotency_key == failed.idempotency_key
    assert recovered.action.status == ActionStatus.SUCCESS
    assert service.retry_action(failed.action_id).outcome == "ALREADY_RESOLVED"
    with recovery_db() as session:
        assert session.query(OutboundAction).filter_by(lead_id=str(lead_id)).count() == 1
        error = session.query(ErrorQueueRecord).filter_by(action_id=str(failed.action_id)).one()
        assert error.failure_status == "RESOLVED"
        assert error.attempt_count == 2


def test_retry_exhaustion_is_bounded_and_message_cap_is_not_bypassed(recovery_db):
    lead_id, service, failed = setup_failure(recovery_db, max_attempts=2)
    exhausted = service.retry_action(failed.action_id)
    assert exhausted.outcome == "RETRY_FAILED"
    assert service.retry_action(failed.action_id).outcome == "RETRY_EXHAUSTED"
    with recovery_db() as session:
        error = session.query(ErrorQueueRecord).filter_by(action_id=str(failed.action_id)).one()
        assert error.failure_status == "EXHAUSTED" and error.attempt_count == 2

    capped_id, capped_service, capped = setup_failure(recovery_db, cap=1)
    capped_service.messaging_failure_mode = False
    result = capped_service.retry_action(capped.action_id)
    assert result.outcome == "MESSAGE_CAP_REACHED"
    with recovery_db() as session:
        assert session.get(LeadRecord, str(capped_id)).status == LeadStatus.HANDED_OVER.value
        assert (
            session.query(OutboundAction).filter_by(lead_id=str(capped_id)).one().attempt_count == 1
        )


def test_optout_before_retry_skips_and_pending_unknown_outcome_escalates(recovery_db):
    lead_id, service, failed = setup_failure(recovery_db)
    with session_scope(recovery_db) as session:
        row = session.get(LeadRecord, str(lead_id))
        row.opted_out = True
        row.status = LeadStatus.OPTED_OUT.value
    service.messaging_failure_mode = False
    skipped = service.retry_action(failed.action_id)
    assert skipped.outcome == "ACTION_SKIPPED"
    with recovery_db() as session:
        skipped_action = session.query(OutboundAction).filter_by(lead_id=str(lead_id)).one()
        assert skipped_action.status == "SKIPPED"
        assert (
            session.query(ErrorQueueRecord)
            .filter_by(action_id=str(failed.action_id), failure_status="HUMAN_REVIEW")
            .count()
            == 1
        )

    pending_lead = add_scored_lead(recovery_db)
    with session_scope(recovery_db) as session:
        pending = OutboundAction(
            id=str(uuid4()),
            lead_id=str(pending_lead),
            action_type="MESSAGE_WARM_FOLLOWUP",
            status="PENDING",
            idempotency_key=f"message:test:{pending_lead}",
            message='{"content":"Hello","recipient":"email:riley@example.test"}',
            attempt_count=1,
            created_at=datetime.now(timezone.utc),
        )
        session.add(pending)
        pending_id = pending.id
    unknown = service.retry_action(uuid4())
    assert unknown.outcome == "ACTION_NOT_FOUND"
    unknown = service.retry_action(UUID(pending_id))
    assert unknown.outcome == "UNKNOWN_OUTCOME_REQUIRES_REVIEW"
    with recovery_db() as session:
        assert (
            session.query(ErrorQueueRecord)
            .filter_by(action_id=pending_id, failure_status="HUMAN_REVIEW")
            .count()
            == 1
        )
