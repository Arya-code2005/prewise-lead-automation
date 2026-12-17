"""Conservative field-aware PII and credential redaction for audit copies."""

from __future__ import annotations

import re
from typing import Any

_SENSITIVE_KEYS = {
    "api_key",
    "apikey",
    "authorization",
    "authorization_header",
    "auth_header",
    "access_token",
    "accesstoken",
    "refresh_token",
    "refreshtoken",
    "api_secret",
    "token",
    "password",
    "passwd",
    "secret",
    "credential",
    "credentials",
}
_PII_KEYS = {
    "email",
    "phone",
    "telephone",
    "mobile",
    "sender_id",
    "customer_id",
    "external_customer_id",
    "customer_identifier",
    "instagram_handle",
    "instagram_username",
    "username",
    "senderid",
    "external_submission_id",
    "external_source_event_id",
    "normalized_value",
    "identity_value",
    "name",
    "sender_name",
    "location",
}
_INTERNAL_ID_KEYS = {"lead_id", "event_id", "action_id", "error_id", "audit_id"}
_EMAIL = re.compile(r"(?i)\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b")
_BEARER = re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._~+/=-]+")
_CREDENTIAL_ASSIGNMENT = re.compile(
    r"(?i)(api[_-]?key|access[_-]?token|refresh[_-]?token|token|password|passwd|secret|"
    r"authorization|credential)\s*[:=]\s*(?:Bearer\s+)?[^\s,;]+"
)
_URL_SECRET = re.compile(
    r"(?i)([?&](?:api[_-]?key|access[_-]?token|refresh[_-]?token|token|password|secret)=)[^&#\s]+"
)
_GOOGLE_API_KEY = re.compile(r"\bAIza[0-9A-Za-z_-]{30,}\b")
_PHONE = re.compile(r"(?<!\w)\+?\d[\d .()/-]{6,}\d(?!\w)")


def redact(value: Any) -> Any:
    """Recursively sanitize structured audit/error copies, retaining scalar types."""
    if isinstance(value, dict):
        output = {}
        for key, item in value.items():
            key_text = str(key)
            normalized = key_text.casefold().replace("-", "_").replace(" ", "_")
            if normalized in _SENSITIVE_KEYS:
                output[key] = "[REDACTED_CREDENTIAL]"
            elif normalized in _PII_KEYS:
                output[key] = "[REDACTED_PII]" if item is not None else None
            elif normalized in _INTERNAL_ID_KEYS:
                output[key] = item
            else:
                output[key] = redact(item)
        return output
    if isinstance(value, list):
        return [redact(item) for item in value]
    if isinstance(value, tuple):
        return tuple(redact(item) for item in value)
    if not isinstance(value, str):
        return value

    text = _URL_SECRET.sub(r"\1[REDACTED]", value)
    text = _BEARER.sub("Bearer [REDACTED_CREDENTIAL]", text)
    text = _CREDENTIAL_ASSIGNMENT.sub(r"\1=[REDACTED_CREDENTIAL]", text)
    text = re.sub(r"\bsk-[A-Za-z0-9_-]{8,}\b", "[REDACTED_CREDENTIAL]", text)
    text = _GOOGLE_API_KEY.sub("[REDACTED_CREDENTIAL]", text)
    text = _EMAIL.sub("[REDACTED_EMAIL]", text)
    text = _PHONE.sub("[REDACTED_PHONE]", text)
    return text
