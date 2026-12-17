from datetime import datetime, timezone
from decimal import Decimal
from uuid import UUID, uuid4

import pytest

from app.domain.enums import LeadSource, LeadStatus, SensitiveCategory
from app.domain.models import Evidence, NormalizedLead, Qualification
from app.repositories.database import (
    build_engine,
    create_session_factory,
    initialize_database,
    session_scope,
)
from app.repositories.lead_repository import SqlAlchemyLeadRepository
from app.repositories.models import LeadRecord, OutboundAction, WebhookEvent
from app.services.lead_scoring import LeadScoringService


@pytest.fixture
def scoring_db(tmp_path):
    engine = build_engine(f"sqlite:///{tmp_path / 'scoring.sqlite'}")
    initialize_database(engine)
    factory = create_session_factory(engine)
    yield factory
    engine.dispose()


def add_lead(factory, qualification=None, status=LeadStatus.QUALIFYING, marker=None):
    lead = NormalizedLead(
        lead_id=uuid4(),
        source=LeadSource.WEBSITE,
        received_at=datetime.now(timezone.utc),
        message="Synthetic inquiry",
    )
    with session_scope(factory) as session:
        repository = SqlAlchemyLeadRepository(session)
        repository.create(lead)
        row = session.get(LeadRecord, str(lead.lead_id))
        row.status = status.value
        if qualification is not None:
            repository.save_qualification(lead.lead_id, qualification)
        if marker:
            repository.record_activity(
                lead.lead_id,
                {"activity_type": marker, "description": "test prerequisite", "metadata": {}},
            )
    return lead.lead_id


def complete_qualification(**updates):
    fields = {
        "need": "website redesign and checkout integration",
        "budget_text": "around 3000 USD",
        "budget_amount": Decimal("3000"),
        "currency": "USD",
        "timeline": "next month",
        "decision_maker": True,
        "evidence": [
            Evidence(field_name="need", source_text="website redesign and checkout integration"),
            Evidence(field_name="budget", source_text="around 3000 USD"),
            Evidence(field_name="timeline", source_text="next month"),
            Evidence(field_name="decision_maker", source_text="I decide"),
        ],
    }
    fields.update(updates)
    return Qualification(**fields)


def test_score_persists_across_sessions_and_transitions(scoring_db):
    lead_id = add_lead(scoring_db, complete_qualification())
    result = LeadScoringService(scoring_db).score_lead(lead_id)
    assert result.outcome == "SCORED"
    assert result.score_result is not None
    with scoring_db() as session:
        repository = SqlAlchemyLeadRepository(session)
        row = session.get(LeadRecord, str(lead_id))
        persisted = repository.get_score(lead_id)
        assert row.status == LeadStatus.SCORED.value
        assert persisted == result.score_result
        assert persisted.rubric_version == "v1"
        assert any(
            a.activity_type == "SCORING_COMPLETED" for a in repository.get_activity_history(lead_id)
        )


def test_replay_does_not_duplicate_scoring_activity(scoring_db):
    lead_id = add_lead(scoring_db, complete_qualification())
    service = LeadScoringService(scoring_db)
    assert service.score_lead(lead_id).outcome == "SCORED"
    assert service.score_lead(lead_id).outcome == "ALREADY_SCORED"
    with scoring_db() as session:
        history = SqlAlchemyLeadRepository(session).get_activity_history(lead_id)
        assert sum(a.activity_type == "SCORING_COMPLETED" for a in history) == 1


def test_changed_qualification_allows_justified_rescore(scoring_db):
    lead_id = add_lead(scoring_db, complete_qualification())
    service = LeadScoringService(scoring_db)
    service.score_lead(lead_id)
    revised = complete_qualification(consultation_requested=True)
    with session_scope(scoring_db) as session:
        SqlAlchemyLeadRepository(session).save_qualification(lead_id, revised)
    assert service.score_lead(lead_id).outcome == "SCORED"
    assert service.score_lead(lead_id).outcome == "ALREADY_SCORED"
    with scoring_db() as session:
        history = SqlAlchemyLeadRepository(session).get_activity_history(lead_id)
        assert sum(a.activity_type == "SCORING_UPDATED" for a in history) == 1


def test_stale_qualification_snapshot_is_rejected(scoring_db):
    lead_id = add_lead(scoring_db, complete_qualification())
    result = LeadScoringService(scoring_db).score_lead(lead_id, "stale-digest")
    assert result.outcome == "STALE_QUALIFICATION"
    with scoring_db() as session:
        assert session.get(LeadRecord, str(lead_id)).classification is None


def test_awaiting_and_incomplete_leads_are_not_scored(scoring_db):
    awaiting = add_lead(scoring_db, complete_qualification(), LeadStatus.AWAITING_CLARIFICATION)
    incomplete = add_lead(scoring_db, Qualification(need="website redesign"))
    service = LeadScoringService(scoring_db)
    assert service.score_lead(awaiting).outcome == "AWAITING_CLARIFICATION"
    assert service.score_lead(incomplete).outcome == "QUALIFICATION_INCOMPLETE"


def test_exhausted_incomplete_qualification_can_be_scored(scoring_db):
    lead_id = add_lead(
        scoring_db, Qualification(need="website redesign"), marker="CLARIFICATION_EXHAUSTED"
    )
    result = LeadScoringService(scoring_db).score_lead(lead_id)
    assert result.outcome == "SCORED"
    assert result.score_result.numeric_score == 3
    assert result.requires_human_review
    with scoring_db() as session:
        scored = next(
            activity
            for activity in SqlAlchemyLeadRepository(session).get_activity_history(lead_id)
            if activity.activity_type == "SCORING_COMPLETED"
        )
        assert scored.metadata_json["requires_human_review"] is True


def test_no_response_path_allows_conservative_scoring(scoring_db):
    lead_id = add_lead(
        scoring_db, Qualification(need="website redesign"), marker="CLARIFICATION_NO_RESPONSE"
    )
    result = LeadScoringService(scoring_db).score_lead(lead_id)
    assert result.outcome == "SCORED"
    assert result.requires_human_review


@pytest.mark.parametrize(
    "status", [LeadStatus.CLOSED, LeadStatus.HANDED_OVER, LeadStatus.OPTED_OUT]
)
def test_protected_statuses_remain_unchanged(scoring_db, status):
    lead_id = add_lead(scoring_db, complete_qualification(), status)
    result = LeadScoringService(scoring_db).score_lead(lead_id)
    assert result.outcome == "PROTECTED_STATUS"
    with scoring_db() as session:
        assert session.get(LeadRecord, str(lead_id)).status == status.value


def test_opted_out_flag_blocks_scoring_even_if_status_is_qualifying(scoring_db):
    lead_id = add_lead(scoring_db, complete_qualification())
    with session_scope(scoring_db) as session:
        session.get(LeadRecord, str(lead_id)).opted_out = True
    result = LeadScoringService(scoring_db).score_lead(lead_id)
    assert result.outcome == "OPTED_OUT"
    with scoring_db() as session:
        row = session.get(LeadRecord, str(lead_id))
        assert row.status == LeadStatus.QUALIFYING.value
        assert row.classification is None


def test_sensitive_qualification_is_handed_to_human_without_score(scoring_db):
    lead_id = add_lead(
        scoring_db,
        complete_qualification(sensitive_category=SensitiveCategory.COMPLAINT),
    )
    result = LeadScoringService(scoring_db).score_lead(lead_id)
    assert result.outcome == "HUMAN_REVIEW_REQUIRED"
    with scoring_db() as session:
        row = session.get(LeadRecord, str(lead_id))
        assert row.status == LeadStatus.HANDED_OVER.value
        assert row.classification is None


def test_optout_qualification_is_opted_out_without_score(scoring_db):
    lead_id = add_lead(scoring_db, complete_qualification(opt_out_requested=True))
    result = LeadScoringService(scoring_db).score_lead(lead_id)
    assert result.outcome == "OPTED_OUT"
    with scoring_db() as session:
        row = session.get(LeadRecord, str(lead_id))
        assert row.status == LeadStatus.OPTED_OUT.value and row.opted_out
        assert row.classification is None


def test_identity_conflict_event_is_rejected(scoring_db):
    lead_id = add_lead(scoring_db, complete_qualification())
    with session_scope(scoring_db) as session:
        event = WebhookEvent(
            source="WEBSITE",
            external_source_event_id=None,
            lead_id=str(lead_id),
            processing_status="IDENTITY_CONFLICT",
            payload_json={},
        )
        session.add(event)
        session.flush()
        event_id = event.id
    result = LeadScoringService(scoring_db).score_event(UUID(event_id))
    assert result.outcome == "IDENTITY_CONFLICT"
    assert result.requires_human_review
    with scoring_db() as session:
        assert session.get(LeadRecord, str(lead_id)).classification is None


def test_prompt_injection_flag_never_changes_rubric_or_scores(scoring_db):
    lead_id = add_lead(scoring_db, complete_qualification(injection_suspected=True))
    result = LeadScoringService(scoring_db).score_lead(lead_id)
    assert result.outcome == "HUMAN_REVIEW_REQUIRED"
    with scoring_db() as session:
        row = session.get(LeadRecord, str(lead_id))
        assert row.status == LeadStatus.HANDED_OVER.value
        assert row.classification is None


def test_score_write_failure_rolls_back_score_status_and_activity(scoring_db, monkeypatch):
    lead_id = add_lead(scoring_db, complete_qualification())
    original = SqlAlchemyLeadRepository.record_activity

    def fail_after_transition(self, current_lead_id, activity):
        if activity["activity_type"] == "SCORING_COMPLETED":
            raise RuntimeError("synthetic persistence failure")
        return original(self, current_lead_id, activity)

    monkeypatch.setattr(SqlAlchemyLeadRepository, "record_activity", fail_after_transition)
    with pytest.raises(RuntimeError, match="synthetic persistence failure"):
        LeadScoringService(scoring_db).score_lead(lead_id)
    with scoring_db() as session:
        row = session.get(LeadRecord, str(lead_id))
        assert row.status == LeadStatus.QUALIFYING.value
        assert row.classification is None
        history = SqlAlchemyLeadRepository(session).get_activity_history(lead_id)
        assert not any(a.activity_type.startswith("SCORING_") for a in history)
        assert session.query(OutboundAction).count() == 0


def test_scoring_has_no_outbound_delivery_side_effects(scoring_db):
    lead_id = add_lead(scoring_db, complete_qualification())
    result = LeadScoringService(scoring_db).score_lead(lead_id)
    assert result.outcome == "SCORED"
    with scoring_db() as session:
        assert session.query(OutboundAction).count() == 0
