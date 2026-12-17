import json
from datetime import datetime, timezone
from pathlib import Path
from uuid import UUID

import pytest
from pydantic import ValidationError

from app.capture.normalization import clean_email, clean_handle, clean_phone, clean_text
from app.capture.schemas import InstagramPayload, WebsitePayload
from app.capture.service import CaptureService
from app.domain.enums import LeadSource
from app.repositories.database import (
    build_engine,
    create_session_factory,
    initialize_database,
    session_scope,
)
from app.repositories.supporting import WebhookEventRepository


def test_channel_normalizers_and_cleaning():
    ig = InstagramPayload(
        sender_id="x",
        instagram_username=" @MyHandle ",
        sender_name="  Ada   Lovelace ",
        message="  مرحبا  世界  ",
    )
    web = WebsitePayload(
        message=" inquiry ",
        email=" Ada+tag@Example.TEST ",
        phone="+1 (202) 555-0100",
        company=" Acme  Co ",
        location=" Montréal ",
    )
    assert clean_handle(ig.instagram_username) == "myhandle"
    assert clean_text(ig.sender_name) == "Ada Lovelace"
    assert ig.message.strip() == "مرحبا  世界"
    assert clean_email(web.email) == "ada+tag@example.test"
    assert clean_phone(web.phone) == "+12025550100"
    assert clean_phone("(202) 555-0100") == "2025550100"


def test_persisted_event_normalizes_deterministically(tmp_path):
    engine = build_engine(f"sqlite:///{tmp_path / 'n.sqlite'}")
    initialize_database(engine)
    factory = create_session_factory(engine)
    body = json.loads(Path("tests/fixtures/website_lead.json").read_text(encoding="utf-8"))
    with session_scope(factory) as session:
        event = WebhookEventRepository(session).add(
            "WEBSITE", body["external_submission_id"], payload=body
        )
        event_id = event.id
    with factory() as session:
        service = CaptureService(WebhookEventRepository(session))
        first = service.normalize_event(__import__("uuid").UUID(event_id))
        second = service.normalize_event(__import__("uuid").UUID(event_id))
        assert first == second
        assert first.source == LeadSource.WEBSITE
        assert first.contact.email == "jamie@example.test"
        assert first.metadata["company"] == "Example Studio"
        assert first.received_at.tzinfo is not None
    engine.dispose()


def test_blank_optional_fields_and_website_metadata():
    payload = WebsitePayload(
        message="  inquiry  ",
        name="  Ada   Lovelace ",
        email="  ",
        phone=" ",
        company=" Acme   Ltd ",
        location=" Montréal ",
        service_interest=" Web design ",
    )
    from app.capture.normalization import normalize_website

    lead = normalize_website(payload, "evt", datetime.now(timezone.utc))
    assert lead.contact.email is None and lead.contact.phone is None
    assert lead.contact.name == "Ada Lovelace"
    assert lead.message == "inquiry"
    assert lead.metadata["company"] == "Acme Ltd"
    assert lead.metadata["location"] == "Montréal"
    assert lead.metadata["service_interest"] == "Web design"


def test_malformed_persisted_payload_is_explicit_error(tmp_path):
    engine = build_engine(f"sqlite:///{tmp_path / 'bad.sqlite'}")
    initialize_database(engine)
    factory = create_session_factory(engine)
    with session_scope(factory) as session:
        event = WebhookEventRepository(session).add("INSTAGRAM", None, payload={"message": "bad"})
        event_id = UUID(event.id)
    with factory() as session:
        service = CaptureService(WebhookEventRepository(session))
        with pytest.raises(ValidationError):
            service.normalize_event(event_id)
    engine.dispose()
