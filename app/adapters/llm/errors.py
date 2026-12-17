class LLMError(RuntimeError):
    """Sanitized provider or extraction failure."""

    def __init__(
        self,
        message: str,
        *,
        http_status: int | None = None,
        retry_after_seconds: float | None = None,
    ):
        super().__init__(message)
        self.http_status = http_status
        self.retry_after_seconds = retry_after_seconds


class AuthenticationError(LLMError):
    pass


class RateLimitError(LLMError):
    pass


class ProviderError(LLMError):
    def __init__(
        self,
        message: str,
        *,
        failure_category: str = "provider_transient",
        retryable: bool = True,
        http_status: int | None = None,
        retry_after_seconds: float | None = None,
    ):
        super().__init__(
            message,
            http_status=http_status,
            retry_after_seconds=retry_after_seconds,
        )
        self.failure_category = failure_category
        self.retryable = retryable


class EmptyResponseError(LLMError):
    pass


class ExtractionValidationError(LLMError):
    pass
