"""Provider selection for explicit browser inquiry processing."""

import json
import os
from pathlib import Path
from threading import Lock
from typing import Any

from app.adapters.llm.factory import create_llm_client
from app.adapters.llm.offline_inquiry import OfflineInquiryClient
from app.config import PROJECT_ROOT
from app.services.qualification_extraction import QualificationExtractionService

LEDGER_PATH = PROJECT_ROOT / "evaluation" / "results" / "request_ledger.json"
_ledger_lock = Lock()


def live_availability() -> dict[str, Any]:
    """Return configuration state without returning credentials."""
    if os.getenv("LLM_PROVIDER", "fake").strip().casefold() != "gemini":
        reason = "Gemini provider is not selected"
    elif not os.getenv("LLM_MODEL", "").strip():
        reason = "Gemini model is not configured"
    elif not os.getenv("LLM_API_KEY", "").strip():
        reason = "Gemini API key is not configured"
    else:
        reason = None
    try:
        ledger = json.loads(LEDGER_PATH.read_text(encoding="utf-8"))
        remaining = max(0, int(ledger["maximum"]) - int(ledger["requests_used"]))
    except (OSError, ValueError, KeyError, TypeError):
        remaining = None
    if reason is None and remaining is None:
        reason = "Request ledger is unavailable"
    if reason is None and remaining == 0:
        reason = "Request budget is exhausted"
    return {"enabled": reason is None, "remaining": remaining, "reason": reason}


class BrowserRequestBudget:
    """Reserve against the existing persistent evaluation request cap."""

    def reserve(self, variant: str, case_id: str) -> None:
        from evaluation.runner import RequestBudget

        with _ledger_lock:
            if not LEDGER_PATH.exists():
                raise ValueError("The existing provider request ledger is unavailable")
            budget = RequestBudget(LEDGER_PATH, preflight_attempts=0)
            budget.reserve(variant, case_id)


class CustomerContextClient:
    """Include customer-supplied company and location with the inquiry text."""

    def __init__(self, client, context: dict[str, Any]):
        self.client = client
        self.context = context
        self.provider = client.provider
        self.model_id = client.model_id
        self.token_usage = None
        self.latency_ms = None
        self.request_id = None

    def extract(self, prompt_version: str, prompt: str, payload: dict[str, Any]) -> dict[str, Any]:
        try:
            return self.client.extract(
                prompt_version, prompt, {**payload, "customer_context": self.context}
            )
        finally:
            self.token_usage = getattr(self.client, "token_usage", None)
            self.latency_ms = getattr(self.client, "latency_ms", None)


def inquiry_extraction(mode: str, event_id: str, payload: dict[str, Any]):
    context = {
        key: payload[key] for key in ("company", "location", "service_interest") if payload.get(key)
    }
    if mode == "offline":
        client = OfflineInquiryClient()
    elif mode == "live":
        from evaluation.runner import BudgetedClient

        client = BudgetedClient(
            create_llm_client("gemini"), BrowserRequestBudget(), "browser_live", event_id
        )
    else:
        raise ValueError("Unknown qualification mode")
    return QualificationExtractionService(
        CustomerContextClient(client, context),
        prompt_path=str(Path(PROJECT_ROOT) / "prompts" / "qualification_v1.txt"),
        prompt_version="v1",
        max_attempts=1 if mode == "live" else None,
    )
