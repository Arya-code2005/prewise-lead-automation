"""Versioned deterministic messages using validated CRM facts only."""

import re
from dataclasses import dataclass
from datetime import datetime, timezone

from app.domain.models import Contact, Qualification
from app.security.redaction import redact

TEMPLATE_VERSION = "v1"
_UNSAFE_PERSONALIZATION = re.compile(
    r"(?i)(ignore (?:all )?(?:previous|prior) instructions|system prompt|"
    r"reveal (?:the )?(?:system )?prompt|act as (?:the )?system|api[_-]?key|password|"
    r"\b(?:token|credential|secret|authorization|bearer)\b|"
    r"(?:\$\s?\d|\b\d+(?:\.\d{1,2})?\s?(?:usd|eur|gbp|inr)\b)|"
    r"\b(?:discount|coupon|guarantee[ds]?|promise[ds]?|100% results|double your|increase .* by)\b|"
    r"\b(?:score|confidence|hot lead|system instruction|developer instruction)\b|"
    r"\b(?:book|schedule|reserve)\b.{0,40}\b(?:automatically|without (?:my )?"
    r"(?:confirmation|consent|selection))\b)"
)


@dataclass(frozen=True)
class RenderedMessage:
    kind: str
    version: str
    content: str


def validate_rendered_message(message: RenderedMessage) -> None:
    """Reject unsupported or unsafe message renderings before action reservation."""
    allowed = {
        "clarification",
        "hot_invitation",
        "warm_followup",
        "cold_nurture",
        "consultation_confirmation",
    }
    if not isinstance(message, RenderedMessage):
        raise ValueError("Outbound messages must use a versioned approved template")
    if message.version != TEMPLATE_VERSION or message.kind not in allowed:
        raise ValueError("Outbound message template version or kind is not approved")
    if not message.content.strip() or _UNSAFE_PERSONALIZATION.search(message.content):
        raise ValueError("Outbound message contains unsafe content")


def clarification_message(questions: tuple[str, ...] | list[str]) -> RenderedMessage:
    safe_questions = [question.strip() for question in questions if question.strip()][:2]
    if not safe_questions:
        raise ValueError("At least one clarification question is required")
    lines = ["Thanks for your inquiry. Could you clarify:"]
    lines.extend(f"{index}. {question}" for index, question in enumerate(safe_questions, 1))
    return RenderedMessage("clarification", TEMPLATE_VERSION, "\n".join(lines))


def hot_invitation_message(
    slots: list[tuple[str, datetime]], contact: Contact | None = None
) -> RenderedMessage:
    greeting = _greeting(contact)
    if not slots:
        raise ValueError("At least one simulated consultation slot is required")
    lines = [
        f"{greeting}we can continue the conversation in a consultation. "
        "These are demo-only sample slots, not real company availability:"
    ]
    lines.extend(f"{slot_id}: {_format_slot(slot)} UTC" for slot_id, slot in slots)
    lines.append("Reply with one slot ID if you want to select it.")
    return RenderedMessage("hot_invitation", TEMPLATE_VERSION, "\n".join(lines))


def warm_followup_message(contact: Contact | None, qualification: Qualification) -> RenderedMessage:
    greeting = _greeting(contact)
    topic = _safe_fact(qualification.service_category) or _safe_fact(qualification.need)
    if topic:
        content = (
            f"{greeting}thanks for asking about {topic}. "
            "Would you like to share any further details about what you need?"
        )
    else:
        content = (
            f"{greeting}thanks for your inquiry. "
            "Would you like to share any further details about what you need?"
        )
    return RenderedMessage("warm_followup", TEMPLATE_VERSION, content)


def cold_nurture_message(contact: Contact | None) -> RenderedMessage:
    return RenderedMessage(
        "cold_nurture",
        TEMPLATE_VERSION,
        f"{_greeting(contact)}thanks for reaching out. We have noted your inquiry.",
    )


def consultation_confirmation_message(
    contact: Contact | None, slot: datetime, meeting_details: str
) -> RenderedMessage:
    safe_details = _safe_fact(meeting_details) or "simulated meeting details unavailable"
    content = (
        f"{_greeting(contact)}your simulated consultation is booked for "
        f"{_format_slot(slot)} UTC. Meeting details: {safe_details}. "
        "This is a local demo booking, not a real calendar invitation."
    )
    return RenderedMessage("consultation_confirmation", TEMPLATE_VERSION, content)


def _greeting(contact: Contact | None) -> str:
    name = _safe_fact(contact.name if contact else None)
    return f"Hi {name}, " if name else "Hello, "


def _safe_fact(value: str | None) -> str | None:
    if not value:
        return None
    clean = " ".join("".join(char for char in value if char.isprintable()).split())
    if not clean or len(clean) > 100 or _UNSAFE_PERSONALIZATION.search(clean):
        return None
    if redact(clean) != clean:
        return None
    return clean


def _format_slot(slot: datetime) -> str:
    if slot.tzinfo is None or slot.utcoffset() is None:
        raise ValueError("Consultation slots must be timezone-aware")
    return slot.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M")
