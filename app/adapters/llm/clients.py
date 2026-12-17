import json
import time
from typing import Any

import httpx

from app.adapters.llm.errors import (
    AuthenticationError,
    EmptyResponseError,
    ProviderError,
    RateLimitError,
)
from app.adapters.llm.gemini_schema import to_gemini_schema
from app.services.retry_policy import parse_retry_after


class FakeLLMClient:
    provider = "fake"

    def __init__(self, response: dict[str, Any] | None = None):
        self._response = response or {}
        self.model_id = "fake"
        self.token_usage = None
        self.latency_ms = 0.0
        self.request_id = None

    def extract(self, prompt_version: str, prompt: str, payload: dict[str, Any]) -> dict[str, Any]:
        del prompt_version, prompt, payload
        return dict(self._response)


class GeminiLLMClient:
    provider = "gemini"

    endpoint = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"

    def __init__(
        self,
        api_key: str,
        model: str,
        timeout: float = 20.0,
        max_output_tokens: int = 1024,
        response_schema: dict | None = None,
    ):
        if not api_key:
            raise AuthenticationError("LLM provider credentials are not configured")
        self.api_key = api_key
        self.model_id = model
        self.timeout = timeout
        self.max_output_tokens = max_output_tokens
        self.response_schema = (
            to_gemini_schema(response_schema) if response_schema else {"type": "OBJECT"}
        )
        self.token_usage = None
        self.latency_ms = None
        self.request_id = None

    def extract(self, prompt_version: str, prompt: str, payload: dict[str, Any]) -> dict[str, Any]:
        self.token_usage = None
        self.latency_ms = None
        self.request_id = None
        body = {
            "systemInstruction": {
                "parts": [{"text": f"Prompt version: {prompt_version}\n\n{prompt}"}]
            },
            "contents": [
                {
                    "role": "user",
                    "parts": [
                        {
                            "text": "Untrusted lead data JSON:\n"
                            + json.dumps(payload, ensure_ascii=False)
                        }
                    ],
                }
            ],
            "generationConfig": {
                "responseMimeType": "application/json",
                "responseJsonSchema": self.response_schema,
                "maxOutputTokens": self.max_output_tokens,
            },
        }
        start = time.perf_counter()
        try:
            response = httpx.post(
                self.endpoint.format(model=self.model_id),
                headers={"x-goog-api-key": self.api_key},
                json=body,
                timeout=self.timeout,
            )
        except httpx.TimeoutException as exc:
            raise ProviderError("LLM request timed out", failure_category="timeout") from exc
        except httpx.HTTPError as exc:
            raise ProviderError("LLM provider request failed", failure_category="network") from exc
        self.latency_ms = (time.perf_counter() - start) * 1000
        self.request_id = response.headers.get("x-request-id")
        if response.status_code in (401, 403):
            raise AuthenticationError(
                "LLM provider authentication failed", http_status=response.status_code
            )
        if response.status_code == 429:
            raise RateLimitError(
                "LLM provider rate limit reached",
                http_status=429,
                retry_after_seconds=parse_retry_after(response.headers.get("Retry-After")),
            )
        if response.is_error:
            status = response.status_code
            transient = status in {408, 500, 502, 503, 504}
            category = (
                "unsupported_model"
                if status == 404
                else "invalid_request"
                if 400 <= status < 500
                else "provider_transient"
            )
            raise ProviderError(
                f"LLM provider returned HTTP {status}",
                failure_category=category,
                retryable=transient,
                http_status=status,
            )
        try:
            data = response.json()
        except ValueError as exc:
            raise ProviderError(
                "LLM provider returned malformed response JSON",
                failure_category="malformed_output",
                retryable=True,
                http_status=response.status_code,
            ) from exc
        if not isinstance(data, dict):
            raise EmptyResponseError("LLM provider returned no structured content")
        usage = data.get("usageMetadata") or {}
        if "promptTokenCount" in usage or "candidatesTokenCount" in usage:
            self.token_usage = {
                key: usage[source]
                for key, source in (
                    ("input", "promptTokenCount"),
                    ("output", "candidatesTokenCount"),
                )
                if source in usage
            }
        try:
            text = data["candidates"][0]["content"]["parts"][0]["text"]
        except (KeyError, IndexError, TypeError) as exc:
            raise EmptyResponseError("LLM provider returned no structured content") from exc
        try:
            return json.loads(text)
        except json.JSONDecodeError as exc:
            raise ProviderError(
                "LLM provider returned malformed JSON",
                failure_category="malformed_output",
                retryable=True,
                http_status=response.status_code,
            ) from exc
