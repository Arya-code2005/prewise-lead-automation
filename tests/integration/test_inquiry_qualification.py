import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app import demo_ui
from app.adapters.llm.errors import RateLimitError
from app.repositories.database import build_engine, create_session_factory, initialize_database
from app.services import browser_qualification


@pytest.fixture
def inquiry_client(monkeypatch, tmp_path):
    engine = build_engine(f"sqlite:///{(tmp_path / 'inquiries.sqlite3').as_posix()}")
    initialize_database(engine)
    monkeypatch.setattr(demo_ui, "DemoSessionFactory", create_session_factory(engine))
    application = FastAPI()
    application.include_router(demo_ui.router)
    with TestClient(application) as client:
        yield client
    engine.dispose()


def process(client, message, **fields):
    receipt = client.post(
        "/api/demo/inquiries", json={"source": "WEBSITE", "message": message, **fields}
    )
    assert receipt.status_code == 202, receipt.text
    result = client.post("/api/demo/qualify", json={"event_id": receipt.json()["event_id"]})
    assert result.status_code == 201, result.text
    return result.json()


@pytest.mark.parametrize(
    ("message", "classification", "route"),
    [
        (
            "We need a website redesign. Budget 25000 USD. Start next month. "
            "I make the decision. I want a consultation.",
            "HOT",
            "BOOK_CONSULTATION",
        ),
        (
            "We need a website redesign. Budget 2000 USD. Start next year. "
            "Someone else makes the decision.",
            "WARM",
            "FOLLOW_UP",
        ),
        (
            "This is a job application. No budget. Next year. I am not the decision-maker.",
            "COLD",
            "PARK",
        ),
    ],
)
def test_inquiry_text_drives_scoring(inquiry_client, message, classification, route):
    result = process(inquiry_client, message, company="Example Studio")
    assert result["lead"]["classification"] == classification
    assert result["route"] == route
    assert result["lead"]["qualification"]["company"] == "Example Studio"
    assert result["provider"] == "Offline deterministic extraction"


def test_ambiguous_inquiry_uses_clarification(inquiry_client):
    result = process(inquiry_client, "We may need a website someday.", email="jordan@example.test")
    assert result["lead"]["status"] == "AWAITING_CLARIFICATION"
    assert result["lead"]["classification"] is None
    reply = inquiry_client.post(
        "/api/demo/clarify",
        json={
            "lead_id": result["lead_id"],
            "message": "Budget 25000 USD. Start next month. I make the decision.",
        },
    )
    assert reply.status_code == 201, reply.text
    assert reply.json()["lead"]["qualification"]["need"] == "We may need a website someday"
    assert reply.json()["lead"]["qualification"]["budget_amount"] == "25000"


def test_opt_out_stops_automation(inquiry_client):
    result = process(inquiry_client, "Please do not contact me again.")
    assert result["lead"]["status"] == "OPTED_OUT"
    assert result["lead"]["actions"] == []


def test_no_sample_or_expected_label_is_accepted(inquiry_client):
    receipt = inquiry_client.post(
        "/api/demo/inquiries",
        json={"source": "WEBSITE", "message": "We need a website.", "scenario": "hot"},
    )
    assert receipt.status_code == 422
    valid = inquiry_client.post(
        "/api/demo/inquiries", json={"source": "WEBSITE", "message": "We need a website."}
    )
    event_id = valid.json()["event_id"]
    assert (
        inquiry_client.post(
            "/api/demo/qualify", json={"event_id": event_id, "expected_label": "HOT"}
        ).status_code
        == 422
    )


def test_live_requires_configuration_and_confirmation(inquiry_client, monkeypatch):
    monkeypatch.setattr(browser_qualification, "live_availability", lambda: {"enabled": False})
    monkeypatch.setattr(demo_ui, "live_availability", lambda: {"enabled": False})
    receipt = inquiry_client.post(
        "/api/demo/inquiries", json={"source": "WEBSITE", "message": "We need a website."}
    ).json()
    body = {"event_id": receipt["event_id"], "mode": "live"}
    assert inquiry_client.post("/api/demo/qualify", json=body).status_code == 400
    assert (
        inquiry_client.post("/api/demo/qualify", json={**body, "confirm_live": True}).status_code
        == 503
    )


def test_mocked_rate_limit_is_not_a_success(inquiry_client, monkeypatch, tmp_path):
    class LimitedClient:
        provider = "gemini"
        model_id = "mock-model"
        token_usage = latency_ms = request_id = None

        def extract(self, *_args):
            raise RateLimitError("Rate limit", http_status=429)

    ledger = tmp_path / "ledger.json"
    ledger.write_text('{"maximum": 150, "requests_used": 0, "requests": []}', encoding="utf-8")
    monkeypatch.setattr(browser_qualification, "LEDGER_PATH", ledger)
    monkeypatch.setattr(
        browser_qualification, "create_llm_client", lambda _provider: LimitedClient()
    )
    monkeypatch.setattr(demo_ui, "live_availability", lambda: {"enabled": True})
    receipt = inquiry_client.post(
        "/api/demo/inquiries", json={"source": "WEBSITE", "message": "We need a website."}
    ).json()
    response = inquiry_client.post(
        "/api/demo/qualify",
        json={"event_id": receipt["event_id"], "mode": "live", "confirm_live": True},
    )
    assert response.status_code == 201, response.text
    result = response.json()
    assert result["failure"]["http_status"] == 429
    assert result["lead"]["classification"] is None
    assert result["lead"]["actions"] == []
    assert '"requests_used": 1' in ledger.read_text(encoding="utf-8")
