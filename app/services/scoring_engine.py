"""Deterministic qualification scoring and evidence confidence, rubric v1."""

import re

from app.domain.enums import LeadScore
from app.domain.models import Qualification, ScoreResult
from app.services.scoring_rubric import (
    FACTOR_WEIGHTS,
    LOW_CONFIDENCE_THRESHOLD,
    MAX_SCORE,
    RUBRIC_VERSION,
    score_budget,
    score_business_context,
    score_consultation_intent,
    score_decision_authority,
    score_need,
    score_timeline,
)

_FIELD_ALIASES = {
    "need": {"need", "service_category", "service", "requirement"},
    "budget": {"budget", "budget_text", "budget_amount", "currency"},
    "timeline": {"timeline", "urgency"},
    "decision_maker": {"decision_maker", "authority"},
    "business_context": {"company", "company_size", "location", "business"},
    "consultation_intent": {"consultation_requested", "consultation", "meeting"},
}
_CONFLICT_TERMS = ("conflict", "contradict", "uncertain", "ambiguous", "unclear")


def calculate_confidence(qualification: Qualification) -> tuple[float, list[str]]:
    """Return a deterministic evidence-quality heuristic, not a probability."""
    populated = {
        "need": _known_text(qualification.need) or _known_text(qualification.service_category),
        "budget": qualification.budget_amount is not None or _known_text(qualification.budget_text),
        "timeline": _known_text(qualification.timeline) or qualification.urgency.value != "UNKNOWN",
        "decision_maker": qualification.decision_maker is not None,
        "business_context": any(
            _known_text(value)
            for value in (qualification.company, qualification.company_size, qualification.location)
        ),
        "consultation_intent": qualification.consultation_requested,
    }
    completeness = sum(populated.values()) / len(populated)
    evidence_fields = {
        item.field_name.casefold().replace(" ", "_") for item in qualification.evidence
    }
    supported = sum(
        any(alias in evidence_fields for alias in aliases)
        for field, aliases in _FIELD_ALIASES.items()
        if populated[field]
    )
    known_count = sum(populated.values())
    evidence_ratio = supported / known_count if known_count else 0.0
    uncertainty = len(qualification.uncertainty_flags)
    flagged_conflicts = sum(
        any(term in flag.casefold() for term in _CONFLICT_TERMS)
        for flag in qualification.uncertainty_flags
    )
    grouped_evidence: dict[str, list[str]] = {}
    for item in qualification.evidence:
        grouped_evidence.setdefault(item.field_name.casefold(), []).append(item.source_text)
    conflicting_evidence = any(_evidence_conflicts(values) for values in grouped_evidence.values())
    score = 0.35 + 0.35 * completeness + 0.30 * evidence_ratio
    score -= min(0.30, 0.10 * uncertainty)
    qualification_conflict = _qualification_conflicts(qualification)
    if flagged_conflicts or conflicting_evidence or qualification_conflict:
        score -= 0.20
    confidence = round(max(0.0, min(1.0, score)), 2)
    signals = [
        f"completeness={completeness:.2f}",
        f"evidence_coverage={evidence_ratio:.2f}",
        f"uncertainty_flags={uncertainty}",
        "conflicting_evidence="
        f"{str(bool(flagged_conflicts or conflicting_evidence or qualification_conflict)).lower()}",
    ]
    return confidence, signals


def score_qualification(qualification: Qualification) -> ScoreResult:
    """Score only supplied qualification facts; never calls a model or external service."""
    factors = [
        ("Need", *score_need(qualification)),
        ("Timeline", *score_timeline(qualification)),
        ("Budget", *score_budget(qualification)),
        ("Authority", *score_decision_authority(qualification)),
        ("Business context", *score_business_context(qualification)),
        ("Consultation intent", *score_consultation_intent(qualification)),
    ]
    points = [item[1] for item in factors]
    total = min(MAX_SCORE, max(0, sum(points)))
    need_points, timeline_points, budget_points, authority_points, *_ = points
    timeline_evidenced = any(
        item.field_name.casefold().replace(" ", "_") in {"timeline", "urgency"}
        and bool(item.source_text.strip())
        for item in qualification.evidence
    )
    score = LeadScore.COLD if total <= 3 else LeadScore.WARM if total <= 6 else LeadScore.HOT
    hot_eligible = (
        need_points == 3
        and timeline_points == 2
        and timeline_evidenced
        and (budget_points == 2 or authority_points == 1)
    )
    override = None
    if score == LeadScore.HOT and not hot_eligible:
        score = LeadScore.WARM
        lacking = []
        if need_points != 3:
            lacking.append("specific relevant need")
        if timeline_points != 2 or not timeline_evidenced:
            lacking.append("near-term intent")
        if budget_points != 2 and authority_points != 1:
            lacking.append("explicit budget or confirmed authority")
        override = "HOT eligibility failed: " + ", ".join(lacking)
    confidence, confidence_signals = calculate_confidence(qualification)
    lines = [
        f"{name}: {value}/{FACTOR_WEIGHTS[key]} - {detail}"
        for (name, value, detail), key in zip(factors, FACTOR_WEIGHTS)
    ]
    lines.extend((f"Total: {total}/{MAX_SCORE}", f"Classification: {score.value}"))
    if override:
        lines.append(override)
    reason = "\n".join(lines)
    signals = [
        *(f"{key}={points}/{FACTOR_WEIGHTS[key]}" for key, points in zip(FACTOR_WEIGHTS, points)),
        f"hot_eligible={str(hot_eligible).lower()}",
        f"timeline_evidenced={str(timeline_evidenced).lower()}",
        f"low_confidence={str(confidence <= LOW_CONFIDENCE_THRESHOLD).lower()}",
        f"requires_human_review={str(confidence <= LOW_CONFIDENCE_THRESHOLD).lower()}",
        *confidence_signals,
    ]
    return ScoreResult(
        score=score,
        numeric_score=total,
        reason=reason,
        confidence=confidence,
        signals=signals,
        rubric_version=RUBRIC_VERSION,
    )


def _known_text(value: str | None) -> bool:
    return bool(
        value
        and value.strip()
        and value.strip().casefold()
        not in {"unknown", "not sure", "unsure", "n/a", "none", "prefer not to say"}
    )


def _evidence_conflicts(values: list[str]) -> bool:
    if len(values) < 2:
        return False
    amounts = [set(re.findall(r"\b\d+(?:[,.]\d+)?\b", value)) for value in values]
    if len(set.union(*amounts)) > 1 and any(amounts):
        return True
    affirmative = re.compile(r"\b(yes|will|am|is|have|can|confirmed|approved)\b", re.I)
    negative = re.compile(r"\b(no|not|won't|cannot|can't|isn't|aren't|haven't|unconfirmed)\b", re.I)
    return any(affirmative.search(value) for value in values) and any(
        negative.search(value) for value in values
    )


def _qualification_conflicts(qualification: Qualification) -> bool:
    urgency = qualification.urgency.value
    timeline = (qualification.timeline or "").casefold()
    immediate_terms = ("today", "immediate", "asap", "this week", "next week", "soon")
    future_terms = ("long-term", "long term", "next year", "next quarter", "months")
    if urgency == "LONG_TERM" and any(term in timeline for term in immediate_terms):
        return True
    if urgency in {"IMMEDIATE", "SHORT_TERM"} and any(term in timeline for term in future_terms):
        return True
    authority_evidence = " ".join(
        item.source_text.casefold()
        for item in qualification.evidence
        if item.field_name.casefold() in {"decision_maker", "authority"}
    )
    if qualification.decision_maker is True and re.search(
        r"\b(not (?:the )?decision|someone else decides|another person decides)\b",
        authority_evidence,
    ):
        return True
    return (
        qualification.decision_maker is False
        and re.search(r"\b(i (?:make|am) the decision|i decide|i approve)\b", authority_evidence)
        is not None
    )
