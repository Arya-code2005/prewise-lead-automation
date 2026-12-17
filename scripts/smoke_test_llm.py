"""Run one real Gemini qualification request using a synthetic inquiry."""

import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.adapters.llm.errors import LLMError  # noqa: E402
from app.adapters.llm.factory import create_llm_client  # noqa: E402
from app.config import load_project_env  # noqa: E402
from app.domain.enums import LeadSource  # noqa: E402
from app.domain.models import Contact, NormalizedLead, Qualification  # noqa: E402
from app.services.qualification_extraction import QualificationExtractionService  # noqa: E402


def main() -> int:
    """Send a synthetic request and print sanitized result metadata."""
    load_project_env()
    if not os.getenv("LLM_API_KEY"):
        print("Failure: LLM_API_KEY is not configured.")
        print("PowerShell: $env:LLM_API_KEY = '<your Gemini API key>'")
        print("Then run: .\\.venv\\Scripts\\python.exe scripts\\smoke_test_llm.py")
        print("Linux/macOS: export LLM_API_KEY='<your Gemini API key>'")
        print("Then run: ./.venv/bin/python scripts/smoke_test_llm.py")
        return 2

    try:
        client = create_llm_client("gemini")
        sample = NormalizedLead(
            lead_id=uuid4(),
            source=LeadSource.WEBSITE,
            received_at=datetime.now(timezone.utc),
            contact=Contact(name="Synthetic Example"),
            message="I need a small business website. My budget is about 1200 USD next month.",
        )
        result = QualificationExtractionService(client).extract(sample)
    except LLMError:
        print("Failure: Gemini provider request failed (details sanitized).")
        return 1
    except Exception:
        print("Failure: smoke test could not complete (details sanitized).")
        return 1

    print("Provider: Gemini")
    print(f"Model: {result.model_id or 'unknown'}")
    print(f"Prompt version: {result.prompt_version}")
    print(f"Latency ms: {result.latency_ms if result.latency_ms is not None else 'unavailable'}")
    print(f"Token usage: {result.token_usage if result.token_usage is not None else 'unavailable'}")
    if not result.success or result.qualification is None:
        print(f"Failure: qualification extraction failed ({result.error_code or 'unknown'}).")
        return 1
    Qualification.model_validate(result.qualification)
    print("Result: valid Qualification")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
