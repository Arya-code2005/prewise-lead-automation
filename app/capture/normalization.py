import re
from uuid import UUID, uuid5

from app.capture.schemas import InstagramPayload, WebsitePayload
from app.domain.enums import LeadSource
from app.domain.models import Contact, NormalizedLead

LEAD_NAMESPACE = UUID("c3eab23f-c244-4da0-bf49-001e822db666")


def clean_text(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = " ".join(value.split())
    return cleaned or None


def clean_email(value: str | None) -> str | None:
    cleaned = clean_text(value)
    return cleaned.casefold() if cleaned else None


def clean_phone(value: str | None) -> str | None:
    cleaned = clean_text(value)
    if not cleaned:
        return None
    explicit_plus = cleaned.startswith("+")
    digits = re.sub(r"\D", "", cleaned)
    if not digits:
        return None
    return "+" + digits if explicit_plus else digits


def clean_handle(value: str | None) -> str | None:
    cleaned = clean_text(value)
    return (cleaned.lstrip("@").casefold() or None) if cleaned else None


def normalize_instagram(payload: InstagramPayload, event_id: str, received_at) -> NormalizedLead:
    lead_id = uuid5(LEAD_NAMESPACE, f"INSTAGRAM:{event_id}")
    return NormalizedLead(
        lead_id=lead_id,
        source=LeadSource.INSTAGRAM,
        source_event_id=payload.external_event_id,
        received_at=received_at,
        contact=Contact(
            name=clean_text(payload.sender_name),
            email=clean_email(payload.email),
            phone=clean_phone(payload.phone),
            instagram_handle=clean_handle(payload.instagram_username),
        ),
        message=payload.message.strip(),
        metadata={
            "captured_event_id": event_id,
            "sender_id": payload.sender_id,
            "company": clean_text(payload.company),
            "location": clean_text(payload.location),
        },
    )


def normalize_website(payload: WebsitePayload, event_id: str, received_at) -> NormalizedLead:
    lead_id = uuid5(LEAD_NAMESPACE, f"WEBSITE:{event_id}")
    return NormalizedLead(
        lead_id=lead_id,
        source=LeadSource.WEBSITE,
        source_event_id=payload.external_submission_id,
        received_at=received_at,
        contact=Contact(
            name=clean_text(payload.name),
            email=clean_email(payload.email),
            phone=clean_phone(payload.phone),
        ),
        message=payload.message.strip(),
        metadata={
            "captured_event_id": event_id,
            "company": clean_text(payload.company),
            "location": clean_text(payload.location),
            "service_interest": clean_text(payload.service_interest),
        },
    )
