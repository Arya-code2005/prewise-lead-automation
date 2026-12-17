# Capture service

Status: COMPLETE.
Files: capture schemas/service, webhook payload persistence/migration, API routes, fixtures/tests, `docs/lead_capture.md`.
Implementation: Shared service assigns LeadSource, records UTC receive time and persists validated payload JSON as RECEIVED.
Verification: Capture events persisted and read in a second session.
Bugs/fixes: startup hook changed to FastAPI lifespan to remove deprecation warnings; additive migration tested with legacy table.
Risks/assumptions: simulated payload contracts only; no provider signature verification; conflict surfaced as 409.
Blockers: none identified.
Remaining: normalization/deduplication remain later steps.
Next: Step 06 only with authorization.
