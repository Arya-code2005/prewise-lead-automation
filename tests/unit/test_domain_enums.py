from app.domain.enums import (
    ActionStatus,
    LeadScore,
    LeadSource,
    LeadStatus,
    RouteType,
    SensitiveCategory,
    Urgency,
)


def test_enum_values_are_stable_strings() -> None:
    assert LeadSource.INSTAGRAM.value == "INSTAGRAM"
    assert LeadSource.WEBSITE.value == "WEBSITE"
    assert LeadStatus.NEW.value == "NEW"
    assert LeadStatus.BOOKED.value == "BOOKED"
    assert LeadScore.HOT.value == "HOT"
    assert RouteType.HUMAN_REVIEW.value == "HUMAN_REVIEW"
    assert Urgency.UNKNOWN.value == "UNKNOWN"
    assert SensitiveCategory.NONE.value == "NONE"
    assert ActionStatus.SUCCESS.value == "SUCCESS"
