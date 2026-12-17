"""Deterministic factor rules for scoring rubric v1."""

import re
from decimal import Decimal, InvalidOperation

from app.domain.models import Qualification

RUBRIC_VERSION = "v1"
MAX_SCORE = 10
CLASSIFICATION_THRESHOLDS = {"COLD_MAX": 3, "WARM_MIN": 4, "WARM_MAX": 6, "HOT_MIN": 7}
LOW_CONFIDENCE_THRESHOLD = 0.65

FACTOR_WEIGHTS = {
    "need": 3,
    "timeline": 2,
    "budget": 2,
    "decision_maker": 1,
    "business_context": 1,
    "consultation_intent": 1,
}

_UNKNOWN = {"unknown", "not sure", "unsure", "n/a", "none", "prefer not to say"}
_OUT_OF_SCOPE = {
    "unrelated",
    "not a business service",
    "not looking for a service",
    "job application",
    "employment application",
    "spam",
}
_NEAR_TERM = re.compile(
    r"\b(asap|immediately|immediate|today|this week|next week|next month|"
    r"within (?:\d+|one|two|three|four) weeks?|in (?:\d+|one|two|three|four) weeks?|"
    r"within 30 days|next few weeks|near[- ]term|soon)\b",
    re.IGNORECASE,
)
_FUTURE = re.compile(
    r"\b(flexible|no rush|later|next quarter|next year|long[- ]term|"
    r"\d+ months?|q[1-4]|when possible)\b",
    re.IGNORECASE,
)
_ACTIONABLE = re.compile(
    r"\b(redesign|build|develop|integrate|migrate|automate|launch|create|"
    r"optimi[sz]e|audit|rebrand|campaign|e[ -]?commerce|landing page|crm integration)\b",
    re.IGNORECASE,
)
_AMOUNT = re.compile(
    r"(?<![\w.])(?:[$€£]\s*)?(\d[\d,]*(?:\.\d+)?)\s*(k|thousand|m|million)?\b",
    re.IGNORECASE,
)
_NO_BUDGET = re.compile(
    r"\b(no budget|without a budget|don't have a budget|do not have a budget|"
    r"no funds|zero budget|not sure|unknown|prefer not to say)\b",
    re.IGNORECASE,
)
_ZERO_BUDGET = re.compile(
    r"\b(?:budget\s*)?0(?:\.0+)?\s*(?:usd|eur|gbp|dollars?|euros?|pounds?)?\b", re.I
)
_QUALITATIVE_BUDGET = re.compile(
    r"\b(budget|flexible|modest|limited|reasonable|allocated|funds|spend|"
    r"investment|budget range|small budget|large budget|tight budget)\b",
    re.IGNORECASE,
)


def score_need(qualification: Qualification) -> tuple[int, str]:
    need = _meaningful_text(qualification.need) or _meaningful_text(qualification.service_category)
    if not need:
        return 0, "missing customer need"
    text = need.casefold().strip(" .,!?:;")
    if any(phrase in text for phrase in _OUT_OF_SCOPE):
        return 0, "explicitly outside the supported service inquiry"
    words = re.findall(r"[a-z0-9]+", text)
    informative = [
        word
        for word in words
        if word
        not in {
            "i",
            "we",
            "need",
            "want",
            "looking",
            "for",
            "help",
            "with",
            "a",
            "an",
            "the",
            "my",
            "our",
            "some",
        }
    ]
    if _ACTIONABLE.search(text) and len(informative) >= 2:
        return 3, "specific actionable requirement"
    if len(informative) >= 2 or _meaningful_text(qualification.service_category):
        return 2, "identifiable service requirement"
    return 1, "broad relevant inquiry"


def score_timeline(qualification: Qualification) -> tuple[int, str]:
    timeline = _meaningful_text(qualification.timeline)
    if qualification.urgency.value == "IMMEDIATE":
        return 2, "immediate urgency"
    if qualification.urgency.value == "SHORT_TERM":
        return 2, "near-term urgency"
    if qualification.urgency.value == "LONG_TERM":
        return 1, "explicit long-term intent"
    if not timeline:
        return 0, "timeline unknown"
    if _NEAR_TERM.search(timeline):
        return 2, "explicit immediate or near-term timeline"
    if _FUTURE.search(timeline):
        return 1, "explicit future or flexible timeline"
    return 0, "no actionable timeline"


def score_budget(qualification: Qualification) -> tuple[int, str]:
    amount = qualification.budget_amount
    if amount is not None:
        if not amount.is_finite() or amount <= Decimal("0"):
            return 0, "budget amount is zero or invalid"
        return 2, "explicit positive budget amount"

    text = _meaningful_text(qualification.budget_text)
    if not text or _NO_BUDGET.search(text) or _ZERO_BUDGET.search(text):
        return 0, "budget unknown or explicitly absent"
    amounts = _positive_amounts(text)
    if amounts:
        return 2, "explicit positive amount or credible numeric range"
    if _QUALITATIVE_BUDGET.search(text):
        return 1, "qualitative budget information"
    return 0, "budget information is not usable"


def score_decision_authority(qualification: Qualification) -> tuple[int, str]:
    if qualification.decision_maker is True:
        return 1, "decision-making authority confirmed"
    if qualification.decision_maker is False:
        return 0, "customer is not the decision-maker"
    return 0, "decision-making authority unknown"


def score_business_context(qualification: Qualification) -> tuple[int, str]:
    context = (
        qualification.company,
        qualification.company_size,
    )
    if any(_meaningful_text(item) for item in context):
        return 1, "meaningful company or business context supplied"
    return 0, "business context insufficient"


def score_consultation_intent(qualification: Qualification) -> tuple[int, str]:
    if qualification.consultation_requested:
        return 1, "consultation explicitly requested"
    return 0, "consultation intent not stated"


def _meaningful_text(value: str | None) -> str | None:
    if value is None:
        return None
    clean = " ".join(value.split()).strip()
    if not clean or clean.casefold().strip(" .,!?:;") in _UNKNOWN:
        return None
    return clean


def _positive_amounts(value: str) -> list[Decimal]:
    amounts: list[Decimal] = []
    for raw, suffix in _AMOUNT.findall(value):
        try:
            amount = Decimal(raw.replace(",", ""))
        except InvalidOperation:
            continue
        multiplier = (suffix or "").casefold()
        if multiplier in {"k", "thousand"}:
            amount *= Decimal("1000")
        elif multiplier in {"m", "million"}:
            amount *= Decimal("1000000")
        if amount > 0:
            amounts.append(amount)
    return amounts
