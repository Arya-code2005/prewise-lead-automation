from datetime import datetime, timezone
from uuid import uuid4

import pytest
from sqlalchemy.exc import IntegrityError

from app.capture.resolution import IdentityResolutionService, ResolutionOutcome
from app.repositories.database import (
    build_engine,
    create_session_factory,
    initialize_database,
    session_scope,
)
from app.repositories.models import (
    ActivityRecord,
    AuditLog,
    ErrorQueueRecord,
    LeadIdentity,
    LeadRecord,
    WebhookEvent,
)


@pytest.fixture
def db(tmp_path):
    engine = build_engine(f"sqlite:///{tmp_path / 'resolve.sqlite'}")
    initialize_database(engine)
    factory = create_session_factory(engine)
    yield factory
    engine.dispose()


def event(source, external_id, email=None, sender=None):
    payload = {"message": "New inquiry"}
    if source == "WEBSITE":
        payload.update(message="New inquiry", email=email)
    else:
        payload.update(message="New inquiry", sender_id=sender or "sender")
    return WebhookEvent(
        source=source,
        external_source_event_id=external_id,
        processing_status="RECEIVED",
        received_at=datetime.now(timezone.utc),
        payload_json=payload,
    )


def test_email_identity_matches_across_channels(db):
    first, second = (
        event("WEBSITE", "w1", "same@example.test"),
        event("INSTAGRAM", "i1", sender="ig"),
    )
    with session_scope(db) as session:
        session.add_all([first, second])
        session.flush()
        svc = IdentityResolutionService(session)
        lead1 = svc.resolve_event(__import__("uuid").UUID(first.id))
        second.payload_json.update(sender_id="ig")
        second.payload_json["email"] = "same@example.test"
        # Verify an exact cross-channel email through the normalized contract.
        from app.domain.enums import LeadSource
        from app.domain.models import Contact, NormalizedLead

        normalized = NormalizedLead(
            lead_id=uuid4(),
            source=LeadSource.INSTAGRAM,
            received_at=datetime.now(timezone.utc),
            contact=Contact(email="same@example.test"),
            message="Again",
        )
        result = svc.resolve(normalized, second)
        assert lead1.outcome == ResolutionOutcome.NEW_LEAD
        assert result.outcome == ResolutionOutcome.EXISTING_LEAD
        assert result.lead_id == lead1.lead_id


def test_name_does_not_match_and_internal_event_replay_is_idempotent(db):
    first = event("WEBSITE", "one")
    first.payload_json.update(name="Same Name")
    second = event("WEBSITE", "two")
    second.payload_json.update(name="Same Name")
    with session_scope(db) as session:
        session.add_all([first, second])
        session.flush()
        service = IdentityResolutionService(session)
        first_result = service.resolve_event(__import__("uuid").UUID(first.id))
        second_result = service.resolve_event(__import__("uuid").UUID(second.id))
        repeated = service.resolve_event(__import__("uuid").UUID(first.id))
        assert first_result.lead_id != second_result.lead_id
        assert repeated.outcome == ResolutionOutcome.DUPLICATE_EVENT
    with db() as session:
        assert session.query(LeadRecord).count() == 2
        assert session.query(ActivityRecord).count() == 2


def test_conflicting_email_phone_persists_review_and_replay_is_safe(db):
    first, second = event("WEBSITE", "a"), event("WEBSITE", "b")
    incoming = event("WEBSITE", "conflict", "a@example.test")
    incoming.payload_json["phone"] = "+442071838750"
    with session_scope(db) as session:
        session.add_all([first, second, incoming])
        session.flush()
        for lead, email, phone in (
            (first, "a@example.test", "+14155550100"),
            (second, "b@example.test", "+442071838750"),
        ):
            record = LeadRecord(
                id=str(uuid4()),
                source="WEBSITE",
                message="prior",
                status="OPTED_OUT",
                opted_out=True,
                received_at=datetime.now(timezone.utc),
                qualification={"need": "preserve"},
                classification="HOT",
                numeric_score=9,
                score_reason="prior",
                confidence=0.9,
                score_signals=[],
                rubric_version="r1",
            )
            session.add(record)
            session.flush()
            session.add_all(
                [
                    LeadIdentity(
                        lead_id=record.id,
                        identity_type="email",
                        namespace="global",
                        normalized_value=email,
                    ),
                    LeadIdentity(
                        lead_id=record.id,
                        identity_type="phone",
                        namespace="global",
                        normalized_value=phone,
                    ),
                ]
            )
        session.flush()
        service = IdentityResolutionService(session)
        result = service.resolve_event(__import__("uuid").UUID(incoming.id))
        replay = service.resolve_event(__import__("uuid").UUID(incoming.id))
        assert result.outcome == replay.outcome == ResolutionOutcome.IDENTITY_CONFLICT
    with db() as session:
        assert session.query(LeadRecord).count() == 2
        stored = session.get(WebhookEvent, incoming.id)
        assert stored.lead_id is None
        assert stored.processing_status == "IDENTITY_CONFLICT"
        assert "HUMAN_REVIEW_REQUIRED" in stored.error_details
        assert session.query(ActivityRecord).count() == 0
        review = session.query(ErrorQueueRecord).filter_by(event_id=incoming.id).one()
        assert review.failure_status == "HUMAN_REVIEW"
        assert review.error_code == "identity_conflict"
        audits = session.query(AuditLog).all()
        assert audits, [(item.correlation_ref, item.operation) for item in audits]
        audit = session.query(AuditLog).filter_by(correlation_ref=incoming.id).one()
        assert audit.decision == "HUMAN_REVIEW_REQUIRED"


@pytest.mark.parametrize(
    "status,opted_out", [("OPTED_OUT", True), ("CLOSED", False), ("HANDED_OVER", False)]
)
def test_existing_lead_status_and_qualification_are_preserved(db, status, opted_out):
    from app.domain.enums import LeadSource
    from app.domain.models import Contact, NormalizedLead

    existing_id = uuid4()
    captured = event("WEBSITE", "old")
    incoming_event = event("WEBSITE", "new")
    with session_scope(db) as session:
        existing = LeadRecord(
            id=str(existing_id),
            source="WEBSITE",
            message="old inquiry",
            status=status,
            opted_out=opted_out,
            email="keep@example.test",
            received_at=datetime.now(timezone.utc),
            qualification={"need": "existing"},
            classification="WARM",
            numeric_score=5,
            score_reason="old",
            confidence=0.8,
            score_signals=["old"],
            rubric_version="v1",
        )
        session.add_all([existing, captured, incoming_event])
        session.flush()
        session.add(
            LeadIdentity(
                lead_id=existing.id,
                identity_type="email",
                namespace="global",
                normalized_value="match@example.test",
            )
        )
        session.flush()
        normalized = NormalizedLead(
            lead_id=uuid4(),
            source=LeadSource.WEBSITE,
            received_at=datetime.now(timezone.utc),
            contact=Contact(email="match@example.test", phone="+14155550100"),
            message="new inquiry",
        )
        result = IdentityResolutionService(session).resolve(normalized, incoming_event)
        assert result.outcome == ResolutionOutcome.EXISTING_LEAD
    with db() as session:
        row = session.get(LeadRecord, str(existing_id))
        assert row.status == status and row.opted_out is opted_out
        assert row.email == "keep@example.test"
        assert row.qualification == {"need": "existing"}
        assert row.classification == "WARM" and row.numeric_score == 5
        assert session.query(LeadRecord).count() == 1


def test_identity_uniqueness_conflict_rolls_back_and_reresolves(db):

    captured = event("WEBSITE", "race", "race@example.test")
    with session_scope(db) as session:
        session.add(captured)
        session.flush()
        event_id = __import__("uuid").UUID(captured.id)
    with db() as session:
        service = IdentityResolutionService(session)
        original_resolve = service.resolve
        calls = 0

        def simulate_worker_a(lead, webhook):
            nonlocal calls
            calls += 1
            if calls == 1:
                with session_scope(db) as worker_a:
                    record = LeadRecord(
                        id=str(uuid4()),
                        source="WEBSITE",
                        message="A",
                        status="NEW",
                        received_at=datetime.now(timezone.utc),
                    )
                    worker_a.add(record)
                    worker_a.flush()
                    worker_a.add(
                        LeadIdentity(
                            lead_id=record.id,
                            identity_type="email",
                            namespace="global",
                            normalized_value="race@example.test",
                        )
                    )
                raise IntegrityError(
                    "insert identity",
                    {},
                    Exception(
                        "UNIQUE constraint failed: lead_identities.identity_type, "
                        "lead_identities.namespace, lead_identities.normalized_value"
                    ),
                )
            return original_resolve(lead, webhook)

        service.resolve = simulate_worker_a
        result = service.resolve_event(event_id)
        assert result.outcome == ResolutionOutcome.EXISTING_LEAD
        assert calls == 2
        session.commit()
    with db() as session:
        assert session.query(LeadRecord).count() == 1
        assert (
            session.query(LeadIdentity).filter_by(normalized_value="race@example.test").count() == 1
        )
        stored_event = session.get(WebhookEvent, str(event_id))
        assert stored_event.lead_id == str(result.lead_id)
        assert session.query(ActivityRecord).count() == 1
