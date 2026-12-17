class LLMError(RuntimeError):
    """Sanitized provider or extraction failure."""


class AuthenticationError(LLMError):
    pass


class RateLimitError(LLMError):
    pass


class ProviderError(LLMError):
    pass


class EmptyResponseError(LLMError):
    pass


class ExtractionValidationError(LLMError):
    pass
