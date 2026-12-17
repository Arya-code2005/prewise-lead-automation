"""Deterministic routing with safety and workflow-state precedence."""

from uuid import UUID

from app.domain.enums import LeadScore, LeadStatus, RouteType, SensitiveCategory
from app.domain.models import Qualification, RoutingDecision, ScoreResult

_EXTRACTION_FAILURES = {"QUALIFICATION_FAILED", "EXTRACTION_FAILED", "RESULT_DISCARDED"}


def route_lead(
    lead_id: UUID,
    status: LeadStatus,
    score: ScoreResult | None,
    qualification: Qualification | None,
    *,
    opted_out: bool = False,
    event_status: str | None = None,
) -> RoutingDecision:
    """Return a route without LLM or external calls."""
    status = LeadStatus(status)
    if opted_out or (qualification and qualification.opt_out_requested):
        return _decision(lead_id, RouteType.NO_ACTION, "Opt-out blocks all automated messaging")
    if status == LeadStatus.OPTED_OUT:
        return _decision(lead_id, RouteType.NO_ACTION, "Lead is opted out")
    if status == LeadStatus.CLOSED:
        return _decision(lead_id, RouteType.NO_ACTION, "Closed leads receive no automated action")
    if status == LeadStatus.BOOKED:
        return _decision(lead_id, RouteType.NO_ACTION, "Consultation is already booked")
    if event_status == "IDENTITY_CONFLICT":
        return _decision(lead_id, RouteType.HUMAN_REVIEW, "Identity conflict requires human review")
    if status == LeadStatus.HANDED_OVER:
        return _decision(
            lead_id, RouteType.HUMAN_REVIEW, "Lead is handed over; automated follow-up is blocked"
        )
    if event_status in _EXTRACTION_FAILURES:
        return _decision(lead_id, RouteType.HUMAN_REVIEW, "Qualification extraction failed")
    if qualification and (
        qualification.sensitive_category != SensitiveCategory.NONE
        or qualification.injection_suspected
    ):
        return _decision(lead_id, RouteType.HUMAN_REVIEW, "Sensitive or injection inquiry")
    if score and score.confidence <= 0.65:
        return _decision(lead_id, RouteType.HUMAN_REVIEW, "Low confidence requires human review")
    if status == LeadStatus.AWAITING_CLARIFICATION:
        return _decision(
            lead_id, RouteType.FOLLOW_UP, "Deliver the approved pending clarification questions"
        )
    if score is None:
        return _decision(lead_id, RouteType.NO_ACTION, "No persisted score is available")
    if score.score == LeadScore.HOT:
        return _decision(
            lead_id, RouteType.BOOK_CONSULTATION, "HOT lead eligible for consultation offer"
        )
    if score.score == LeadScore.WARM:
        return _decision(
            lead_id, RouteType.FOLLOW_UP, "WARM lead eligible for personalized follow-up"
        )
    return _decision(lead_id, RouteType.PARK, "COLD lead parked without an unnecessary message")


def _decision(lead_id: UUID, route: RouteType, reason: str) -> RoutingDecision:
    return RoutingDecision(
        lead_id=lead_id,
        route=route,
        reason=reason,
        requires_human_review=route == RouteType.HUMAN_REVIEW,
    )
