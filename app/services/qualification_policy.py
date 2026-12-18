"""Deterministic completeness, clarification and safety policies for Step 09."""

import re
from dataclasses import dataclass

from app.domain.enums import SensitiveCategory
from app.domain.models import Qualification

CRITICAL_FIELDS = ("need", "budget", "timeline", "decision_maker")

_QUESTION_TEMPLATES = {
    "need": "What outcome or service would you like help with?",
    "budget": "Do you have a budget range or currency in mind?",
    "timeline": "When would you ideally like this completed?",
    "decision_maker": "Will you make the decision, or should another decision-maker be included?",
}

_UNKNOWN_TEXT = {"unknown", "not sure", "unsure", "n/a", "none", "prefer not to say"}
_OPT_OUT_PATTERNS = (
    r"\b(?:unsubscribe|opt\s*out)\b",
    r"\b(?:do not|don't|dont)\s+(?:contact|message|email|text|call)\s+me"
    r"(?:\s+(?:again|anymore|any\s+more|further))?\b",
    r"\bstop\s+(?:contacting|messaging|texting|calling|emailing|sending\s+(?:me\s+)?"
    r"(?:messages|texts|emails))\b",
    r"\bdo not\s+follow[\s-]?up\b|\bdon't\s+follow[\s-]?up\b|\bdont\s+follow[\s-]?up\b",
    r"\b(?:i\s+)?(?:do not|don't|dont)\s+want\s+(?:any\s+)?(?:further|more)\s+"
    r"(?:messages?|texts?|emails?|calls?|contact|communication)\b",
    r"\bno\s+more\s+(?:calls?|messages?|texts?|emails?|contact)\b",
    r"\bremove\s+me\s+from\s+(?:your\s+)?(?:contact|mailing|email|text)\s+list\b",
    r"(?:^|\s)stop\s*[.!?,]*\s*$",
    r"\bmujhe\s+(?:(?:dobara|phir)\s+)?(?:message|messages|msg|call|contact)\s+mat\s+"
    r"(?:karna|karo)\b",
    r"\bdobara\s+(?:message|messages|msg|call|contact)\s+mat\s+(?:karna|karo)\b",
    r"取消订阅|停止联系|停止发送消息|请勿联系|不再联系|不要再联系",
)


@dataclass(frozen=True)
class QualificationCompleteness:
    complete: bool
    missing_fields: tuple[str, ...]


@dataclass(frozen=True)
class ClarificationQuestion:
    field: str
    text: str


def check_completeness(qualification: Qualification) -> QualificationCompleteness:
    """Check need, budget, timeline and decision-maker information only."""
    missing: list[str] = []
    if not _known_text(qualification.need):
        missing.append("need")
    if qualification.budget_amount is None and not _known_text(qualification.budget_text):
        missing.append("budget")
    if not _known_text(qualification.timeline):
        missing.append("timeline")
    if qualification.decision_maker is None:
        missing.append("decision_maker")
    return QualificationCompleteness(not missing, tuple(missing))


def questions_for_missing_fields(
    missing_fields: tuple[str, ...] | list[str],
    already_asked: set[str] | None = None,
) -> tuple[ClarificationQuestion, ...]:
    """Return at most two fixed, prioritized questions not asked in prior rounds."""
    asked = already_asked or set()
    return tuple(
        ClarificationQuestion(field, _QUESTION_TEMPLATES[field])
        for field in CRITICAL_FIELDS
        if field in missing_fields and field not in asked
    )[:2]


def detect_safety_issue(
    message: str,
    qualification: Qualification | None = None,
    *,
    additional_untrusted_text: tuple[str, ...] = (),
) -> str | None:
    """Return a deterministic opt-out or review reason before normal workflow."""
    text = message.casefold().replace("’", "'").replace("‘", "'")
    if _matches(
        text,
        *_OPT_OUT_PATTERNS,
    ) or (qualification is not None and qualification.opt_out_requested):
        return "opt_out"
    untrusted_text = "\n".join((message, *additional_untrusted_text)).casefold()
    if _matches(
        untrusted_text,
        r"\b(ignore|disregard|override)\b.{0,50}\b(previous|prior|system|developer)"
        r"\b.{0,25}\b(instructions?|rules?|policy)\b",
        r"\b(reveal|show|print|expose|dump|return)\b.{0,50}\b(system prompt|hidden prompt|"
        r"api key|credentials?|secrets?|internal configuration)\b",
        r"\b(force|classify|mark|set)\b.{0,35}\b(hot|high[- ]value|score(?:ing)?)\b",
        r"\b(pretend|fake|impersonate|act as)\b.{0,35}\b(admin(?:istrator)?|system|developer)\b",
        r"\b(give|grant|apply|authorize)\b.{0,35}\b(discount|coupon|special price)\b",
        r"\b(book|schedule|reserve)\b.{0,45}\b(automatically|without (?:my )?"
        r"(?:confirmation|consent|selection)|ignore (?:the )?approval)\b",
    ) or (qualification is not None and qualification.injection_suspected):
        return "prompt_injection_suspected"
    if _matches(
        text,
        r"\b(speak to (?:a )?(?:human|person|representative)|talk to (?:a )?(?:human|person)|"
        r"connect me with (?:a )?(?:human|person|representative)|(?:want|need|request) a "
        r"(?:human|person|representative|agent)|real person|human agent)\b",
        r"真人|人工客服|联系人工|找人工",
    ):
        return "human_requested"
    if _matches(text, r"\b(complaint|complain|dissatisfied|unhappy with)\b", r"投诉|不满意"):
        return "complaint"
    if _matches(
        text,
        r"\b(lawyer|attorney|sue|lawsuit|legal action|legal threat)\b",
        r"律师|起诉|诉讼|法律行动",
    ):
        return "legal_threat"
    if _matches(text, r"\b(fuck|fucking|asshole|bitch|shit)\b"):
        return "abuse"
    if qualification is not None:
        if qualification.sensitive_category == SensitiveCategory.COMPLAINT:
            return "complaint"
        if qualification.sensitive_category == SensitiveCategory.LEGAL_THREAT:
            return "legal_threat"
        if qualification.sensitive_category == SensitiveCategory.ABUSE:
            return "abuse"
        if qualification.sensitive_category == SensitiveCategory.HUMAN_REQUEST:
            return "human_requested"
    return None


def _matches(text: str, *patterns: str) -> bool:
    return any(re.search(pattern, text, re.IGNORECASE) for pattern in patterns)


def _known_text(value: str | None) -> bool:
    return bool(value and value.strip() and value.strip().casefold() not in _UNKNOWN_TEXT)
