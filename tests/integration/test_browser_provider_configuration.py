import json

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app import demo_ui
from app.services import browser_qualification


def test_configured_live_option_is_rendered_without_a_provider_call(monkeypatch, tmp_path):
    ledger = tmp_path / "ledger.json"
    ledger.write_text(json.dumps({"maximum": 150, "requests_used": 52}), encoding="utf-8")
    monkeypatch.setattr(browser_qualification, "LEDGER_PATH", ledger)
    monkeypatch.setenv("LLM_PROVIDER", "gemini")
    monkeypatch.setenv("LLM_MODEL", "example-model")
    monkeypatch.setenv("LLM_API_KEY", "synthetic-test-value")
    application = FastAPI()
    application.include_router(demo_ui.router)
    with TestClient(application) as client:
        page = client.get("/demo")
        status = client.get("/api/demo/providers").json()["live"]
    assert page.status_code == 200
    assert '<option value="offline">Offline Demo</option>' in page.text
    assert '<option value="live">Live AI Qualification (Gemini)</option>' in page.text
    assert status == {"enabled": True, "remaining": 98, "reason": None}
    assert "synthetic-test-value" not in page.text
    assert json.loads(ledger.read_text(encoding="utf-8"))["requests_used"] == 52


def test_unavailable_live_option_explains_missing_configuration(monkeypatch, tmp_path):
    monkeypatch.setattr(browser_qualification, "LEDGER_PATH", tmp_path / "missing.json")
    monkeypatch.setenv("LLM_PROVIDER", "gemini")
    monkeypatch.setenv("LLM_MODEL", "example-model")
    monkeypatch.delenv("LLM_API_KEY", raising=False)
    assert browser_qualification.live_availability()["reason"] == "Gemini API key is not configured"
    assert browser_qualification.live_availability()["enabled"] is False


def test_live_mode_selects_gemini_factory_without_calling_provider(monkeypatch):
    calls = []

    class StubGemini:
        provider = "gemini"
        model_id = "example-model"

    def factory(provider):
        calls.append(provider)
        return StubGemini()

    monkeypatch.setattr(browser_qualification, "create_llm_client", factory)
    offline = browser_qualification.inquiry_extraction("offline", "event", {})
    assert offline.client.provider == "offline_rules"
    assert calls == []
    live = browser_qualification.inquiry_extraction("live", "event", {})
    assert live.client.provider == "gemini"
    assert calls == ["gemini"]
