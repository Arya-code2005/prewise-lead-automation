# Retry and repair

Status: Complete.
Files changed: `tests/unit/test_gemini_client.py`; existing extraction service unchanged.
Implementation: Existing bounded retry/repair remains; authentication failure is terminal, repair succeeds after invalid schema data, and exhaustion returns a failure result.
Verification: Mocked tests verify one-attempt auth failure, bounded 3-attempt provider retry, repair success and validation exhaustion; included in 76 passing tests.
Bugs/fixes: No retry-policy defect found; malformed provider JSON now maps to a sanitized provider error.
Risks/assumptions: Retry cap remains three attempts; retryable provider failures may incur repeated request charges.
Blockers: None for mocked verification.
Remaining: Live provider retry behavior is unverified.
Next action: No change before Step 09; live smoke is optional and must be authorized.
