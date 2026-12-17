from datetime import datetime, timedelta, timezone
from decimal import Decimal
from uuid import UUID, uuid4

import pytest
from sqlalchemy import inspect, text
from sqlalchemy.exc import IntegrityError

from app.domain.enums import ActionStatus, LeadScore, LeadSource, RouteType
from app.domain.models import ActionResult, Contact, NormalizedLead, Qualification, ScoreResult
from app.repositories.database import (
    build_engine,
    create_session_factory,
    initialize_database,
    session_scope,
)
from app.repositories.lead_repository import SqlAlchemyLeadRepository
from app.repositories.supporting import (
    AuditLogRepository,
    ErrorQueueRepository,
    IdentityRepository,
    OutboundActionRepository,
    WebhookEventRepository,
)


@pytest.fixture
def database(tmp_path):
    engine = build_engine(f"sqlite:///{tmp_path / 'isolated.sqlite'}")
    initialize_database(engine)
    factory = create_session_factory(engine)
    yield engine, factory
    engine.dispose()


def make_lead(**overrides):
    values = dict(
        lead_id=uuid4(),
        source=LeadSource.WEBSITE,
        received_at=datetime.now(timezone.utc),
        contact=Contact(email="Lead@Example.test"),
        message="Looking for a site",
    )
    values.update(overrides)
    return NormalizedLead(**values)


def test_lead_persistence_qualification_score_and_update(database):
    _, factory = database
    lead = make_lead()
    with session_scope(factory) as session:
        repo = SqlAlchemyLeadRepository(session)
        repo.create(lead)
        repo.save_qualification(lead.lead_id, Qualification(budget_amount=Decimal("123.450")))
        repo.save_score(
            lead.lead_id,
            ScoreResult(
                score=LeadScore.WARM,
                numeric_score=7,
                reason="Need and budget stated",
                confidence=0.75,
                signals=["budget"],
                rubric_version="r1",
            ),
        )
    with factory() as session:
        repo = SqlAlchemyLeadRepository(session)
        assert repo.get_by_id(lead.lead_id).lead_id == lead.lead_id
        assert repo.get_by_id(lead.lead_id).source == LeadSource.WEBSITE
        assert repo.get_qualification(lead.lead_id).budget_amount == Decimal("123.450")
        assert repo.get_score(lead.lead_id).signals == ["budget"]
        assert repo.find_by_contact(Contact(email="lead@example.test"))[0].lead_id == lead.lead_id
        updated = lead.model_copy(update={"message": "Updated request"})
        repo.update(updated)
        assert repo.get_by_id(lead.lead_id).message == "Updated request"


def test_optional_contact_activity_and_rollback(database):
    _, factory = database
    lead = make_lead(contact=Contact())
    with session_scope(factory) as session:
        repo = SqlAlchemyLeadRepository(session)
        repo.create(lead)
        repo.record_activity(lead.lead_id, {"activity_type": "CAPTURED", "description": "Created"})
    with factory() as session:
        assert len(SqlAlchemyLeadRepository(session).get_activity_history(lead.lead_id)) == 1
    with pytest.raises(RuntimeError):
        with session_scope(factory) as session:
            SqlAlchemyLeadRepository(session).record_activity(
                lead.lead_id, {"activity_type": "ROLLBACK"}
            )
            raise RuntimeError("rollback")
    with factory() as session:
        assert len(SqlAlchemyLeadRepository(session).get_activity_history(lead.lead_id)) == 1


def test_init_preserves_data_foreign_keys_and_duplicate_identity(database):
    engine, factory = database
    lead = make_lead()
    with session_scope(factory) as session:
        SqlAlchemyLeadRepository(session).create(lead)
    initialize_database(engine)
    assert "leads" in inspect(engine).get_table_names()
    with factory() as session:
        assert SqlAlchemyLeadRepository(session).get_by_id(lead.lead_id) is not None
        with pytest.raises(IntegrityError):
            IdentityRepository(session).add(lead.lead_id, "email", "lead@example.test", "WEBSITE")
            session.flush()
            session.rollback()


def test_recovery_schema_additive_migration_preserves_existing_rows(database):
    engine, factory = database
    with session_scope(factory) as session:
        event = WebhookEventRepository(session).add(
            "WEBSITE", None, payload={"message": "synthetic preserved event"}
        )
        error = ErrorQueueRepository(session).add(
            "legacy_operation",
            "legacy_failure",
            "synthetic prior error",
            event_id=UUID(event.id),
        )
        event_id, error_id = event.id, error.id
    with engine.begin() as connection:
        connection.execute(text("ALTER TABLE webhook_events DROP COLUMN processing_started_at"))
        connection.execute(text("ALTER TABLE error_queue DROP COLUMN action_id"))
        connection.execute(text("ALTER TABLE error_queue DROP COLUMN recovery_metadata"))
    initialize_database(engine)
    initialize_database(engine)
    webhook_columns = {column["name"] for column in inspect(engine).get_columns("webhook_events")}
    error_columns = {column["name"] for column in inspect(engine).get_columns("error_queue")}
    assert "processing_started_at" in webhook_columns
    assert {"action_id", "recovery_metadata"} <= error_columns
    with factory() as session:
        event = WebhookEventRepository(session).get(UUID(event_id))
        error = ErrorQueueRepository(session).get(UUID(error_id))
        assert event.payload_json == {"message": "synthetic preserved event"}
        assert error.description == "synthetic prior error"


def test_webhook_constraints_and_missing_ids(database):
    _, factory = database
    with session_scope(factory) as session:
        repo = WebhookEventRepository(session)
        first = repo.add("WEBSITE", "same-id")
        repo.add("INSTAGRAM", "same-id")
        repo.add("WEBSITE", None)
        repo.add("WEBSITE", None)
        event_id = first.id
    with factory() as session:
        assert WebhookEventRepository(session).get(__import__("uuid").UUID(event_id))
        with pytest.raises(IntegrityError):
            WebhookEventRepository(session).add("WEBSITE", "same-id")
        session.rollback()
        assert WebhookEventRepository(session).add("WEBSITE", "after-rollback")


def test_action_error_and_audit_persistence(database):
    _, factory = database
    lead = make_lead()
    when = datetime.now(timezone.utc)
    result = ActionResult(
        action_id=uuid4(),
        lead_id=lead.lead_id,
        action_type=RouteType.FOLLOW_UP,
        status=ActionStatus.SUCCESS,
        idempotency_key="key-1",
        external_reference="ref-1",
        created_at=when,
    )
    retry_at = when + timedelta(minutes=5)
    with session_scope(factory) as session:
        SqlAlchemyLeadRepository(session).create(lead)
        action = OutboundActionRepository(session).add(result)
        error = ErrorQueueRepository(session).add(
            "send",
            "SAFE",
            "sanitized",
            lead_id=lead.lead_id,
            attempt_count=2,
            max_attempts=5,
            retry_eligible_at=retry_at,
        )
        audit = AuditLogRepository(session).add(
            "extract", lead_id=lead.lead_id, model_identifier="fake-model", prompt_version="p1"
        )
        action_id, error_id, audit_id = action.id, error.id, audit.id
    with factory() as session:
        persisted = OutboundActionRepository(session).get_by_idempotency_key("key-1")
        assert persisted.id == action_id and persisted.status == "SUCCESS"
        assert persisted.external_reference == "ref-1"
        assert session.get(type(error), error_id).attempt_count == 2
        log = session.get(type(audit), audit_id)
        assert log.model_identifier == "fake-model" and log.prompt_version == "p1"
        assert log.latency_ms is None and log.token_usage is None


@pytest.mark.parametrize("numeric,confidence", [(-1, 0.5), (11, 0.5), (5, -0.1), (5, 1.1)])
def test_score_constraints_enforced_by_database(database, numeric, confidence):
    _, factory = database
    lead = make_lead()
    with session_scope(factory) as session:
        SqlAlchemyLeadRepository(session).create(lead)
    with factory() as session:
        with pytest.raises(IntegrityError):
            session.execute(
                text("UPDATE leads SET numeric_score=:n, confidence=:c WHERE id=:id"),
                {"n": numeric, "c": confidence, "id": str(lead.lead_id)},
            )
            session.flush()
        session.rollback()


@pytest.mark.parametrize("numeric,confidence", [(0, 0), (10, 1)])
def test_score_constraint_boundaries_accepted(database, numeric, confidence):
    _, factory = database
    lead = make_lead()
    with session_scope(factory) as session:
        SqlAlchemyLeadRepository(session).create(lead)
        session.execute(
            text("UPDATE leads SET numeric_score=:n, confidence=:c WHERE id=:id"),
            {"n": numeric, "c": confidence, "id": str(lead.lead_id)},
        )


def test_audit_and_error_credentials_redacted_from_storage(database):
    _, factory = database
    secret = "sk-test1234567890"
    with session_scope(factory) as session:
        audit = AuditLogRepository(session).add(
            "test",
            masked_input={"api_key": f"api_key={secret}"},
            sanitized_model_output={"token": f"token={secret}"},
        )
        error = ErrorQueueRepository(session).add("test", "E", f"password={secret}")
        audit_id, error_id = audit.id, error.id
    with factory() as session:
        stored_audit = session.get(type(audit), audit_id)
        stored_error = session.get(type(error), error_id)
        persisted = str(stored_audit.masked_input) + str(stored_audit.sanitized_model_output)
        persisted += stored_error.description
        assert secret not in persisted
        assert "[REDACTED]" in persisted or "[REDACTED_CREDENTIAL]" in persisted


def test_atomic_commit_and_later_failure_rollback(database):
    _, factory = database
    lead = make_lead()
    with session_scope(factory) as session:
        SqlAlchemyLeadRepository(session).create(lead)
        AuditLogRepository(session).add("same-transaction", lead_id=lead.lead_id)
    with factory() as session:
        assert SqlAlchemyLeadRepository(session).get_by_id(lead.lead_id)
        assert (
            session.query(
                __import__("app.repositories.models", fromlist=["AuditLog"]).AuditLog
            ).count()
            == 1
        )
    with pytest.raises(RuntimeError):
        with session_scope(factory) as session:
            AuditLogRepository(session).add("rollback", lead_id=lead.lead_id)
            raise RuntimeError("forced later failure")
    with factory() as session:
        assert (
            session.query(
                __import__("app.repositories.models", fromlist=["AuditLog"]).AuditLog
            ).count()
            == 1
        )
        session.rollback()
        assert session.execute(text("PRAGMA foreign_keys")).scalar() == 1
        with pytest.raises(IntegrityError):
            session.execute(
                text(
                    "INSERT INTO activity_history "
                    "(id, lead_id, activity_type, description, metadata_json, created_at) "
                    "VALUES ('bad','missing','x','x','{}','2026-01-01')"
                )
            )
            session.flush()
            session.rollback()
