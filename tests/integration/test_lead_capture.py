import json
from datetime import timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError

from app.main import app, get_session
from app.repositories.database import build_engine, create_session_factory, initialize_database
from app.repositories.models import AuditLog, LeadRecord, OutboundAction, WebhookEvent
from app.repositories.supporting import WebhookEventRepository


@pytest.fixture
def capture_client(tmp_path):
    engine = build_engine(f"sqlite:///{tmp_path / 'capture.sqlite'}")
    initialize_database(engine)
    factory = create_session_factory(engine)

    def session_override():
        with factory() as session:
            yield session

    app.dependency_overrides[get_session] = session_override
    client = TestClient(app)
    yield client, factory
    app.dependency_overrides.clear()
    engine.dispose()


def fixture(name):
    return json.loads((Path("tests/fixtures") / name).read_text(encoding="utf-8"))


def test_capture_both_sources_persists_only_inbound_events(capture_client):
    client, factory = capture_client
    ig = client.post("/api/v1/webhooks/instagram", json=fixture("instagram_lead.json"))
    web = client.post("/api/v1/webhooks/website", json=fixture("website_lead.json"))
    assert ig.status_code == web.status_code == 202
    assert ig.json()["source"] == "instagram"
    assert web.json()["source"] == "website"
    with factory() as session:
        events = session.query(WebhookEvent).all()
        assert len(events) == 2
        assert {event.source for event in events} == {"INSTAGRAM", "WEBSITE"}
        assert all(
            event.payload_json and event.processing_status == "IDENTITY_RESOLVED"
            for event in events
        )
        assert all(event.received_at.tzinfo in (None, timezone.utc) for event in events)
        assert session.query(LeadRecord).count() == 2
        assert session.query(OutboundAction).count() == 0
        assert session.query(AuditLog).count() == 0


def test_optional_fields_missing_external_id_and_duplicate(capture_client):
    client, factory = capture_client
    body = {"sender_id": "anon-1", "message": "Hello"}
    one = client.post("/api/v1/webhooks/instagram", json=body)
    two = client.post("/api/v1/webhooks/instagram", json=body)
    assert one.status_code == two.status_code == 202
    with factory() as session:
        assert session.query(WebhookEvent).count() == 2
    body["external_event_id"] = "same"
    assert client.post("/api/v1/webhooks/instagram", json=body).status_code == 202
    assert client.post("/api/v1/webhooks/instagram", json=body).status_code == 409
    body["sender_id"] = "different-source"
    assert (
        client.post(
            "/api/v1/webhooks/website",
            json={"message": "Inquiry", "external_submission_id": "same"},
        ).status_code
        == 202
    )


@pytest.mark.parametrize(
    "body",
    [
        {"sender_id": "x", "message": "  "},
        {"sender_id": 4, "message": "Hi"},
        {"sender_id": "x", "message": "x" * 10001},
    ],
)
def test_invalid_or_unusable_payloads_rejected(capture_client, body):
    client, _ = capture_client
    assert client.post("/api/v1/webhooks/instagram", json=body).status_code == 422


def test_routes_docs_and_root_health(capture_client):
    client, _ = capture_client
    assert client.get("/").status_code == 200
    assert client.get("/health").status_code == 200
    paths = client.get("/openapi.json").json()["paths"]
    assert "/api/v1/webhooks/instagram" in paths
    assert "/api/v1/webhooks/website" in paths


def test_database_failure_returns_safe_503_without_partial_event(capture_client, monkeypatch):
    client, factory = capture_client

    def fail_add(*_args, **_kwargs):
        raise OperationalError("insert", {}, Exception("password=synthetic-secret"))

    monkeypatch.setattr(WebhookEventRepository, "add", fail_add)
    response = client.post(
        "/api/v1/webhooks/instagram",
        json={"sender_id": "synthetic", "message": "Please contact me"},
    )
    assert response.status_code == 503
    assert "synthetic-secret" not in response.text
    assert "password=" not in response.text
    with factory() as session:
        assert session.query(WebhookEvent).count() == 0
