from datetime import datetime, timezone
from email.utils import format_datetime
from unittest.mock import patch
from uuid import uuid4

import httpx
import pytest

from app.adapters.llm.clients import GeminiLLMClient
from app.adapters.llm.errors import ProviderError
from app.domain.enums import LeadSource
from app.domain.models import NormalizedLead, Qualification
from app.services.qualification_extraction import QualificationExtractionService
from app.services.retry_policy import (
    FailureCategory,
    RetryPolicy,
    RetrySettings,
    classify_failure,
    parse_retry_after,
)


def response(status=200, headers=None, body=None):
    if body is None:
        body = {"candidates": [{"content": {"parts": [{"text": '{"need":"website"}'}]}}]}
    return httpx.Response(
        status, headers=headers, json=body, request=httpx.Request("POST", "https://test")
    )


def provider():
    return GeminiLLMClient(
        "synthetic-secret", "gemini-test", response_schema=Qualification.model_json_schema()
    )


def lead():
    return NormalizedLead(
        lead_id=uuid4(),
        source=LeadSource.WEBSITE,
        received_at=datetime.now(timezone.utc),
        message="Need a synthetic website.",
    )


def test_failure_classification_distinguishes_permanent_and_transient():
    assert classify_failure(ProviderError("temporary", failure_category="timeout")).retryable
    assert (
        classify_failure(
            ProviderError("model", failure_category="unsupported_model", retryable=False)
        ).category
        == FailureCategory.UNSUPPORTED_MODEL
    )
    assert not classify_failure(
        ProviderError("bad request", failure_category="invalid_request", retryable=False)
    ).retryable


def test_backoff_is_bounded_and_retry_after_is_respected():
    policy = RetryPolicy(
        RetrySettings(max_attempts=3, initial_delay_seconds=1, max_delay_seconds=30),
        uniform=lambda low, high: high,
        sleep=lambda _delay: None,
    )
    assert [policy.delay(attempt) for attempt in (1, 2, 3, 4)] == [1, 2, 4, 8]
    assert policy.delay(3, 20) == 20
    assert policy.delay(3, 120) == 30
    now = datetime(2026, 12, 18, tzinfo=timezone.utc)
    assert parse_retry_after("12", now) == 12
    assert parse_retry_after(format_datetime(now.replace(second=30), usegmt=True), now) == 30
    assert parse_retry_after("invalid", now) is None


def test_retry_after_beyond_inline_limit_is_deferred_not_retried_early():
    policy = RetryPolicy(
        RetrySettings(max_attempts=3, initial_delay_seconds=1, max_delay_seconds=30),
        sleep=lambda _delay: pytest.fail("long Retry-After must be persisted, not slept"),
    )
    with patch(
        "app.adapters.llm.clients.httpx.post",
        return_value=response(429, headers={"Retry-After": "120"}),
    ) as post:
        result = QualificationExtractionService(provider(), retry_policy=policy).extract(lead())
    assert not result.success
    assert result.retry_after_seconds == 120
    assert result.failure_category == "rate_limit"
    assert post.call_count == 1


def test_retryable_http_failure_retries_and_successes_without_fake_fallback():
    policy = RetryPolicy(
        RetrySettings(max_attempts=3, initial_delay_seconds=0, max_delay_seconds=0),
        sleep=lambda _delay: None,
    )
    with patch(
        "app.adapters.llm.clients.httpx.post", side_effect=[response(503), response()]
    ) as post:
        result = QualificationExtractionService(provider(), retry_policy=policy).extract(lead())
    assert result.success and result.model_id == "gemini-test"
    assert result.attempts == 2
    assert post.call_count == 2


def test_unsupported_model_is_permanent_and_not_retried():
    policy = RetryPolicy(
        RetrySettings(max_attempts=3, initial_delay_seconds=0, max_delay_seconds=0),
        sleep=lambda _delay: None,
    )
    with patch("app.adapters.llm.clients.httpx.post", return_value=response(404)) as post:
        result = QualificationExtractionService(provider(), retry_policy=policy).extract(lead())
    assert not result.success and result.qualification is None
    assert result.failure_category == "unsupported_model"
    assert result.http_status == 404 and post.call_count == 1
