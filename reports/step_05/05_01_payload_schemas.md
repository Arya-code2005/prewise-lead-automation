# Payload schemas

Status: COMPLETE.
Files: capture schemas/service, webhook payload persistence/migration, API routes, fixtures/tests, `docs/lead_capture.md`.
Implementation: InstagramPayload and WebsitePayload reject extras, invalid types, whitespace-only and messages over 10,000 characters.
Verification: Schemas compile and endpoint validation tests pass.
Bugs/fixes: startup hook changed to FastAPI lifespan to remove deprecation warnings; additive migration tested with legacy table.
Risks/assumptions: simulated payload contracts only; no provider signature verification; conflict surfaced as 409.
Blockers: none identified.
Remaining: normalization/deduplication remain later steps.
Next: Step 06 only with authorization.
