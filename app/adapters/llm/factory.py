import os

from app.adapters.llm.clients import FakeLLMClient, GeminiLLMClient
from app.config import load_project_env
from app.domain.models import Qualification


def create_llm_client(provider: str | None = None):
    load_project_env()
    name = (provider or os.getenv("LLM_PROVIDER", "fake")).casefold()
    if name == "fake":
        return FakeLLMClient()
    if name == "gemini":
        schema = Qualification.model_json_schema(mode="validation")
        return GeminiLLMClient(
            api_key=os.getenv("LLM_API_KEY", ""),
            model=os.getenv("LLM_MODEL", ""),
            timeout=float(os.getenv("LLM_REQUEST_TIMEOUT", "20")),
            max_output_tokens=int(os.getenv("LLM_MAX_OUTPUT_TOKENS", "1024")),
            response_schema=schema,
        )
    raise ValueError(f"Unsupported LLM provider: {name}")
