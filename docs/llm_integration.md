# LLM Integration

`LLM_PROVIDER=fake` is the offline default. `gemini` selects the HTTPX Gemini `generateContent` adapter; missing credentials raise an explicit authentication error and never silently fall back. Set `LLM_MODEL`, `LLM_API_KEY`, `LLM_REQUEST_TIMEOUT` (default 20), `LLM_MAX_OUTPUT_TOKENS` (1024), `LLM_MAX_ATTEMPTS` (2, capped at 3), and `LLM_PROMPT_VERSION` (v1). The shared configuration loader reads the project-root `.env` for the smoke script and FastAPI startup. Existing process environment variables take precedence over `.env`. The local `.env` is ignored by Git and is never overwritten by the application.

`prompts/qualification_v1.txt` contains trusted extraction instructions. Customer data is sent separately as a JSON user content part. The client requests JSON output using the Qualification JSON Schema and the extraction service always validates locally with Pydantic. Invalid output gets bounded schema feedback repair; authentication errors stop immediately; provider/transient and rate-limit failures are bounded. Failures return `ExtractionResult(success=False, qualification=None, sanitized error_code)`. No score, route, status change, outbound action, or fabricated qualification is produced on failure.

Fake provider can return configured synthetic structured output without network access. Gemini provider metadata (token counts, elapsed request latency, optional request ID) is captured when provided; absent metadata remains null. Raw exception text and keys are not returned.

## Gemini request and schema compatibility

The HTTPX adapter posts to `https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent` with `contents` and a `generationConfig` containing `responseMimeType: application/json`, `responseJsonSchema`, and `maxOutputTokens`. The API key is sent in the `x-goog-api-key` header. It reads the first candidate's first text part and parses that text as JSON. This matches Google's documented `generateContent` endpoint and structured JSON output request model ([API reference](https://ai.google.dev/api/generate-content), [structured output guide](https://ai.google.dev/gemini-api/docs/structured-output)). The API reference marks the older `responseSchema` field deprecated.

Pydantic's `Qualification.model_json_schema()` is converted for Gemini: local `$defs` references are inlined; nullable optional values become type arrays such as `["string", "null"]`; enums and nested required fields are retained; unsupported validation-only keywords are removed. `budget_amount` is represented as a nullable decimal string to avoid JSON floating-point precision loss. The extraction service still validates every response with the strict Pydantic `Qualification` contract. The outbound request body is covered by mocked tests; no live API acceptance has been established.

Provider errors are sanitized: 401/403 become terminal authentication failures; 429 and provider/transport failures follow bounded service retries; malformed/empty responses fail explicitly. Invalid structured data receives bounded repair feedback, then returns a typed failure. Provider metadata (token counts, latency, optional request ID) is retained only when supplied. A Gemini failure never falls back to fake output.

## Live smoke test

The script submits one synthetic inquiry and performs no CRM writes, messages, or bookings. It makes a real provider request and may incur usage charges. It loads the project `.env` before checking for `LLM_API_KEY`; use explicit PowerShell variables when they should override `.env` values.

PowerShell (after configuring `LLM_API_KEY`, `LLM_MODEL`, and `LLM_PROVIDER=gemini`):

```powershell
$env:LLM_API_KEY = '<your Gemini API key>'
$env:LLM_MODEL = '<available Gemini model id>'
$env:LLM_PROVIDER = 'gemini'
.\.venv\Scripts\python.exe scripts\smoke_test_llm.py
```

Linux/macOS:

```sh
export LLM_API_KEY='<your Gemini API key>'
export LLM_MODEL='<available Gemini model id>'
export LLM_PROVIDER=gemini
./.venv/bin/python scripts/smoke_test_llm.py
```

The script prints provider, model, prompt version, latency, token usage, and a validated success or sanitized failure. It never prints the API key.

The user reports a successful live Gemini smoke test using explicitly configured PowerShell variables: model `gemini-3.5-flash-lite`, prompt v1, latency 5205.85 ms, 212 input tokens, 284 output tokens, and a valid `Qualification`. These are user-verified results, not a call executed by Codex.

## Verification and limitations

The mocked provider matrix, request schema, environment loader, precedence, offline fake default, and smoke configuration tests are run with the full suite. Current Gemini live behavior was verified by the user as recorded above. One existing Starlette/HTTPX TestClient deprecation warning remains outside the LLM adapter.
