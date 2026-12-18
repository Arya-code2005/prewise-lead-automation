"""Shared bounded failure classification and backoff for local workflow retries."""

from __future__ import annotations

import os
import random
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from enum import StrEnum
from typing import Callable

from sqlalchemy.exc import DBAPIError, OperationalError


class FailureCategory(StrEnum):
    BUDGET_EXHAUSTED = "budget_exhausted"
    TIMEOUT = "timeout"
    NETWORK = "network"
    RATE_LIMIT = "rate_limit"
    PROVIDER_TRANSIENT = "provider_transient"
    AUTHENTICATION = "authentication"
    UNSUPPORTED_MODEL = "unsupported_model"
    INVALID_REQUEST = "invalid_request"
    EMPTY_RESPONSE = "empty_response"
    MALFORMED_OUTPUT = "malformed_output"
    SCHEMA_VALIDATION = "schema_validation"
    DATABASE_TRANSIENT = "database_transient"
    DATABASE_PERMANENT = "database_permanent"
    BUSINESS_VALIDATION = "business_validation"
    PROTECTED_STATUS = "protected_status"
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class FailureInfo:
    category: FailureCategory
    retryable: bool
    http_status: int | None = None
    retry_after_seconds: float | None = None


def parse_retry_after(value: str | None, now: datetime | None = None) -> float | None:
    if not value:
        return None
    try:
        delay = float(value.strip())
        return max(0.0, delay)
    except ValueError:
        try:
            when = parsedate_to_datetime(value)
        except (TypeError, ValueError, OverflowError):
            return None
        if when.tzinfo is None:
            when = when.replace(tzinfo=timezone.utc)
        current = now or datetime.now(timezone.utc)
        return max(0.0, (when - current).total_seconds())


def classify_failure(error: Exception) -> FailureInfo:
    """Classify only known retryable classes; unknown exceptions are permanent."""
    from app.adapters.llm.errors import (
        AuthenticationError,
        EmptyResponseError,
        LLMError,
        ProviderError,
        RateLimitError,
    )

    if isinstance(error, AuthenticationError):
        return FailureInfo(FailureCategory.AUTHENTICATION, False, error.http_status)
    if isinstance(error, RateLimitError):
        return FailureInfo(
            FailureCategory.RATE_LIMIT,
            True,
            error.http_status,
            error.retry_after_seconds,
        )
    if isinstance(error, EmptyResponseError):
        return FailureInfo(FailureCategory.EMPTY_RESPONSE, True, error.http_status)
    if isinstance(error, ProviderError):
        category = FailureCategory(error.failure_category)
        return FailureInfo(category, error.retryable, error.http_status, error.retry_after_seconds)
    if isinstance(error, LLMError):
        return FailureInfo(FailureCategory.UNKNOWN, False, error.http_status)
    if isinstance(error, OperationalError):
        return FailureInfo(FailureCategory.DATABASE_TRANSIENT, True)
    if isinstance(error, DBAPIError):
        return FailureInfo(FailureCategory.DATABASE_PERMANENT, False)
    return FailureInfo(FailureCategory.UNKNOWN, False)


@dataclass(frozen=True)
class RetrySettings:
    max_attempts: int = 3
    initial_delay_seconds: float = 1.0
    max_delay_seconds: float = 30.0

    @classmethod
    def from_environment(cls) -> RetrySettings:
        attempts = int(os.getenv("RETRY_MAX_ATTEMPTS", "3"))
        initial = float(os.getenv("RETRY_INITIAL_DELAY_SECONDS", "1"))
        maximum = float(os.getenv("RETRY_MAX_DELAY_SECONDS", "30"))
        return cls(max(1, min(attempts, 3)), max(0.0, initial), max(0.0, maximum))


class RetryPolicy:
    """Full-jitter exponential backoff with injectable time/random dependencies."""

    def __init__(
        self,
        settings: RetrySettings | None = None,
        *,
        sleep: Callable[[float], None] = time.sleep,
        uniform: Callable[[float, float], float] = random.uniform,
    ):
        self.settings = settings or RetrySettings.from_environment()
        self.sleep = sleep
        self.uniform = uniform

    def delay(self, failed_attempt: int, retry_after_seconds: float | None = None) -> float:
        ceiling = min(
            self.settings.max_delay_seconds,
            self.settings.initial_delay_seconds * (2 ** max(0, failed_attempt - 1)),
        )
        jittered = self.uniform(0.0, ceiling) if ceiling else 0.0
        requested = max(0.0, retry_after_seconds or 0.0)
        return min(self.settings.max_delay_seconds, max(jittered, requested))

    def wait(self, failed_attempt: int, retry_after_seconds: float | None = None) -> float:
        delay = self.delay(failed_attempt, retry_after_seconds)
        if delay:
            self.sleep(delay)
        return delay

    def can_retry(self, info: FailureInfo, attempts_used: int) -> bool:
        return info.retryable and attempts_used < self.settings.max_attempts
