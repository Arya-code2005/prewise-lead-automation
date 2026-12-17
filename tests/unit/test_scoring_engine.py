from decimal import Decimal

from app.domain.enums import LeadScore, Urgency
from app.domain.models import Evidence, Qualification
from app.services.scoring_engine import calculate_confidence, score_qualification


def test_minimum_score_and_unknown_fields():
    result = score_qualification(Qualification())
    assert result.numeric_score == 0
    assert result.score == LeadScore.COLD
    assert "Budget: 0/2" in result.reason
    assert "Timeline: 0/2" in result.reason


def test_maximum_score_and_deterministic_repeat():
    qualification = Qualification.model_validate(
        {
            "need": "website redesign and checkout integration",
            "service_category": "website development",
            "budget_text": "budget 3000 USD",
            "budget_amount": Decimal("3000"),
            "currency": "USD",
            "timeline": "next week",
            "urgency": Urgency.SHORT_TERM,
            "decision_maker": True,
            "company": "Example Studio",
            "consultation_requested": True,
            "evidence": [
                Evidence(
                    field_name="need", source_text="website redesign and checkout integration"
                ),
                Evidence(field_name="budget", source_text="budget 3000 USD"),
                Evidence(field_name="timeline", source_text="next week"),
                Evidence(field_name="decision_maker", source_text="I make the decision"),
                Evidence(field_name="company", source_text="Example Studio"),
            ],
        }
    )
    result = score_qualification(qualification)
    assert result.numeric_score == 10
    assert result.score == LeadScore.HOT
    assert result == score_qualification(qualification)
    assert result.rubric_version == "v1"


def test_classification_boundaries():
    cases = [
        (Qualification(need="website redesign and integration"), 3, LeadScore.COLD),
        (
            Qualification(need="website redesign and integration", timeline="flexible"),
            4,
            LeadScore.WARM,
        ),
        (
            Qualification(
                need="website redesign and integration",
                timeline="next week",
                budget_text="modest budget",
            ),
            6,
            LeadScore.WARM,
        ),
    ]
    for qualification, expected_points, expected_score in cases:
        result = score_qualification(qualification)
        assert result.numeric_score == expected_points
        assert result.score == expected_score


def test_hot_eligibility_override_and_reason():
    result = score_qualification(
        Qualification(
            need="website redesign and checkout integration",
            timeline="immediately",
            company="Example Studio",
            consultation_requested=True,
        )
    )
    assert result.numeric_score == 7
    assert result.score == LeadScore.WARM
    assert "HOT eligibility failed" in result.reason
    assert "hot_eligible=false" in result.signals


def test_numeric_seven_can_be_hot_when_all_eligibility_rules_pass():
    result = score_qualification(
        Qualification(
            need="website redesign and checkout integration",
            timeline="today",
            budget_text="budget 5000",
            evidence=[Evidence(field_name="timeline", source_text="today")],
        )
    )
    assert result.numeric_score == 7
    assert result.score == LeadScore.HOT
    assert "hot_eligible=true" in result.signals


def test_budget_clarity_not_affordability_and_unknown_authority():
    result = score_qualification(
        Qualification(need="website redesign and checkout integration", budget_text="3000 USD")
    )
    assert result.numeric_score == 5
    assert "Budget: 2/2 - explicit positive amount" in result.reason
    assert "Authority: 0/1" in result.reason


def test_unknown_timeline_and_authority_score_zero():
    result = score_qualification(
        Qualification(need="website redesign and checkout integration", timeline="unknown")
    )
    assert "Timeline: 0/2" in result.reason
    assert "Authority: 0/1" in result.reason


def test_explicit_zero_budget_does_not_earn_clarity_points():
    result = score_qualification(
        Qualification(need="website redesign and checkout integration", budget_text="budget 0")
    )
    assert "Budget: 0/2" in result.reason


def test_conflicting_evidence_reduces_confidence_and_is_flagged():
    base = Qualification(
        need="website redesign",
        evidence=[
            Evidence(field_name="need", source_text="website redesign"),
            Evidence(field_name="budget", source_text="budget 5000"),
        ],
    )
    conflict = base.model_copy(
        update={
            "evidence": [
                *base.evidence,
                Evidence(field_name="need", source_text="unrelated job application"),
            ],
            "uncertainty_flags": ["conflicting need evidence"],
        }
    )
    base_confidence, _ = calculate_confidence(base)
    conflict_confidence, signals = calculate_confidence(conflict)
    assert 0 <= conflict_confidence <= 1
    assert conflict_confidence < base_confidence
    assert "conflicting_evidence=true" in signals


def test_inconsistent_extracted_urgency_reduces_confidence():
    consistent = Qualification(timeline="next week", urgency=Urgency.SHORT_TERM)
    inconsistent = Qualification(timeline="next year", urgency=Urgency.IMMEDIATE)
    consistent_confidence, _ = calculate_confidence(consistent)
    inconsistent_confidence, signals = calculate_confidence(inconsistent)
    assert inconsistent_confidence < consistent_confidence
    assert "conflicting_evidence=true" in signals


def test_low_confidence_is_explicit():
    result = score_qualification(Qualification(need="website redesign"))
    assert result.confidence <= 0.65
    assert "low_confidence=true" in result.signals
    assert "requires_human_review=true" in result.signals
