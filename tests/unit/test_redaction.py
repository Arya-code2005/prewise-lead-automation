from app.security.redaction import redact


def test_nested_structured_pii_and_credentials_are_masked_with_types_preserved():
    value = {
        "event_id": "00123456-7890-1234-5678-012345678901",
        "contact": {
            "name": "Morgan Example",
            "email": "morgan@example.test",
            "phone": "+1 415-555-0182",
        },
        "provider": {
            "api_key": "synthetic-secret",
            "authorization": "Bearer synthetic-bearer-token",
            "status": 503,
        },
        "items": ["Contact morgan@example.test at +1 (415) 555-0182", 7, None],
        "url": "https://example.test/?access_token=synthetic-token&x=1",
    }

    clean = redact(value)

    assert clean["contact"] == {
        "name": "[REDACTED_PII]",
        "email": "[REDACTED_PII]",
        "phone": "[REDACTED_PII]",
    }
    assert clean["provider"]["api_key"] == "[REDACTED_CREDENTIAL]"
    assert "synthetic-bearer-token" not in clean["provider"]["authorization"]
    assert clean["provider"]["status"] == 503
    assert clean["event_id"] == value["event_id"]
    assert "morgan@example.test" not in clean["items"][0]
    assert "415" not in clean["items"][0]
    assert clean["items"][1:] == [7, None]
    assert "synthetic-token" not in clean["url"]


def test_free_text_masks_api_key_email_phone_and_google_style_key():
    text = (
        "Authorization: Bearer token-value API_KEY=synthetic-value "
        "mail jane@example.test phone 2125550188 "
        "AIza0123456789012345678901234567890123"
    )
    clean = redact(text)
    for secret in (
        "token-value",
        "synthetic-value",
        "jane@example.test",
        "2125550188",
        "AIza0123456789012345678901234567890123",
    ):
        assert secret not in clean
