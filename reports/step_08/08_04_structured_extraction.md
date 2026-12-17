# Structured extraction

Status: Complete; live-provider verification pending.
Files changed: Gemini schema converter, adapter, factory, mocked request tests, LLM integration docs.
Implementation: The service strictly validates JSON with the domain `Qualification`; the request uses Gemini `responseJsonSchema`, with refs inlined, null unions encoded, enum values and nested required fields retained, and Decimal budget emitted as a string.
Verification: Outbound request body and response parsing are mocked and checked. Google documents `generateContent`, structured JSON output and nullable type arrays; no live API request was made.
Bugs/fixes: Direct Pydantic schema serialization was replaced with a Gemini-subset conversion; response JSON decode failures are sanitized.
Risks/assumptions: Gemini acceptance may vary by model/release; local Pydantic validation remains authoritative.
Blockers: Live provider verification requires a configured key and authorization.
Remaining: Optional live smoke run.
Next action: Run the documented smoke command when authorized.
