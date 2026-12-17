from uuid import uuid4

import pytest

from app.domain.enums import LeadScore, LeadStatus, RouteType, SensitiveCategory
from app.domain.models import Qualification, ScoreResult
from app.services.routing import route_lead


def score(classification, confidence=0.9):
    return ScoreResult(
        score=classification,
        numeric_score=8 if classification == LeadScore.HOT else 5,
        reason="test reason",
        confidence=confidence,
        rubric_version="v1",
    )


@pytest.mark.parametrize(
    ("classification", "route"),
    [
        (LeadScore.HOT, RouteType.BOOK_CONSULTATION),
        (LeadScore.WARM, RouteType.FOLLOW_UP),
        (LeadScore.COLD, RouteType.PARK),
    ],
)
def test_classification_routes(classification, route):
    result = route_lead(uuid4(), LeadStatus.SCORED, score(classification), Qualification())
    assert result.route == route
    assert result.reason
    assert not result.requires_human_review


def test_low_confidence_at_threshold_requires_review():
    result = route_lead(uuid4(), LeadStatus.SCORED, score(LeadScore.HOT, 0.65), Qualification())
    assert result.route == RouteType.HUMAN_REVIEW
    assert result.requires_human_review


@pytest.mark.parametrize(
    "qualification",
    [
        Qualification(sensitive_category=SensitiveCategory.COMPLAINT),
        Qualification(injection_suspected=True),
    ],
)
def test_safety_overrides_hot_classification(qualification):
    result = route_lead(uuid4(), LeadStatus.SCORED, score(LeadScore.HOT), qualification)
    assert result.route == RouteType.HUMAN_REVIEW


@pytest.mark.parametrize(
    ("status", "opted_out", "route"),
    [
        (LeadStatus.OPTED_OUT, False, RouteType.NO_ACTION),
        (LeadStatus.SCORED, True, RouteType.NO_ACTION),
        (LeadStatus.CLOSED, False, RouteType.NO_ACTION),
        (LeadStatus.BOOKED, False, RouteType.NO_ACTION),
        (LeadStatus.HANDED_OVER, False, RouteType.HUMAN_REVIEW),
    ],
)
def test_protected_statuses_precede_normal_routing(status, opted_out, route):
    result = route_lead(uuid4(), status, score(LeadScore.HOT), Qualification(), opted_out=opted_out)
    assert result.route == route


def test_identity_conflict_and_extraction_failure_require_review():
    lead_id = uuid4()
    assert (
        route_lead(
            lead_id, LeadStatus.QUALIFYING, None, None, event_status="IDENTITY_CONFLICT"
        ).route
        == RouteType.HUMAN_REVIEW
    )
    assert (
        route_lead(
            lead_id, LeadStatus.HANDED_OVER, None, None, event_status="QUALIFICATION_FAILED"
        ).route
        == RouteType.HUMAN_REVIEW
    )


def test_awaiting_clarification_does_not_require_score():
    result = route_lead(uuid4(), LeadStatus.AWAITING_CLARIFICATION, None, Qualification())
    assert result.route == RouteType.FOLLOW_UP
    assert "clarification" in result.reason
