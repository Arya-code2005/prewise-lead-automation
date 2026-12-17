from datetime import datetime, timezone
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.domain.enums import ActionStatus, LeadScore, LeadSource, RouteType
from app.domain.models import (
    ActionResult,
    Contact,
    NormalizedLead,
    Qualification,
    RoutingDecision,
    ScoreResult,
)


@pytest.mark.parametrize("source", [LeadSource.INSTAGRAM, LeadSource.WEBSITE])
def test_normalized_lead_sources_and_optional_contact(source: LeadSource) -> None:
    lead = NormalizedLead(
        lead_id=uuid4(), source=source, received_at=datetime.now(timezone.utc), message="Need help"
    )
    assert lead.contact == Contact()
    assert lead.model_dump(mode="json")["source"] == source.value


def test_lead_requires_message_and_aware_timestamp() -> None:
    with pytest.raises(ValidationError):
        NormalizedLead(
            lead_id=uuid4(), source="WEBSITE", received_at=datetime.now(timezone.utc), message="  "
        )
    with pytest.raises(ValidationError):
        NormalizedLead(
            lead_id=uuid4(), source="WEBSITE", received_at=datetime.now(), message="Hi"
        )
    with pytest.raises(ValidationError):
        NormalizedLead(
            lead_id=uuid4(), source="INVALID", received_at=datetime.now(timezone.utc), message="Hi"
        )


def test_qualification_defaults_and_rejects_extra_or_negative_budget() -> None:
    q = Qualification()
    assert q.need is None and q.budget_amount is None
    assert q.model_dump(mode="json")["urgency"] == "UNKNOWN"
    with pytest.raises(ValidationError):
        Qualification(budget_amount="-1")
    with pytest.raises(ValidationError):
        Qualification(final_route="FOLLOW_UP")


@pytest.mark.parametrize("score", [0, 10])
def test_score_boundaries(score: int) -> None:
    model = ScoreResult(
        score=LeadScore.WARM, numeric_score=score, reason="Evidence", confidence=0,
        rubric_version="v1"
    )
    assert model.confidence == 0
    assert ScoreResult(
        score=LeadScore.WARM, numeric_score=score, reason="Evidence", confidence=1,
        rubric_version="v1"
    ).confidence == 1


@pytest.mark.parametrize("score", [-1, 11])
def test_score_rejects_out_of_range(score: int) -> None:
    with pytest.raises(ValidationError):
        ScoreResult(
            score="COLD", numeric_score=score, reason="Evidence", confidence=0.5,
            rubric_version="v1"
        )


def test_score_rejects_invalid_confidence() -> None:
    for confidence in (-0.1, 1.1):
        with pytest.raises(ValidationError):
            ScoreResult(
                score="WARM", numeric_score=5, reason="Evidence", confidence=confidence,
                rubric_version="v1"
            )


def test_qualification_forbids_score_status_and_route_fields() -> None:
    for field in ("score", "workflow_status", "final_route"):
        with pytest.raises(ValidationError):
            Qualification(**{field: "HOT"})


def test_qualification_evidence_is_preserved() -> None:
    qualification = Qualification(
        need="website", evidence=[{"field_name": "need", "source_text": "Need a website"}]
    )
    assert qualification.evidence[0].source_text == "Need a website"


def test_schema_file_matches_qualification_model() -> None:
    import json
    from pathlib import Path

    schema = json.loads(Path("schemas/qualification.schema.json").read_text(encoding="utf-8"))
    assert schema == Qualification.model_json_schema()


def test_routing_and_action_result() -> None:
    lead_id = uuid4()
    route = RoutingDecision(
        lead_id=lead_id, route=RouteType.FOLLOW_UP, reason="Qualified", requires_human_review=False
    )
    action = ActionResult(
        action_id=uuid4(), lead_id=lead_id, action_type=route.route,
        status=ActionStatus.PENDING, idempotency_key="key-1", created_at=datetime.now(timezone.utc)
    )
    assert action.model_dump(mode="json")["status"] == "PENDING"
