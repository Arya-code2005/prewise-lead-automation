# Provider interface

Status: Complete; live-provider verification pending.
Files changed: Gemini adapter, schema converter, factory, provider test matrix.
Implementation: Gemini and fake clients retain the existing LLMClient protocol; errors are sanitized and provider failures never fall back to fake output.
Verification: HTTPX mocks cover successful response, auth/rate/server errors, timeout, empty/malformed output, metadata, secrets and real-provider failure behavior.
Bugs/fixes: Provider response JSON decoding is now a sanitized ProviderError; per-call metadata is cleared to prevent stale reuse.
Risks/assumptions: Official Gemini request format was checked; live/model-specific behavior remains unverified.
Blockers: No LLM_API_KEY is configured; live call was not authorized.
Remaining: Optional live smoke run.
Next action: Use `scripts/smoke_test_llm.py` when a live call is authorized.
