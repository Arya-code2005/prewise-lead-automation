# API endpoints

Status: COMPLETE.
Files: capture schemas/service, webhook payload persistence/migration, API routes, fixtures/tests, `docs/lead_capture.md`.
Implementation: Two 202 POST endpoints; duplicate event -> generic 409; database SQLAlchemy error -> generic 503.
Verification: HTTP tests pass; both routes appear in OpenAPI.
Bugs/fixes: startup hook changed to FastAPI lifespan to remove deprecation warnings; additive migration tested with legacy table.
Risks/assumptions: simulated payload contracts only; no provider signature verification; conflict surfaced as 409.
Blockers: none identified.
Remaining: normalization/deduplication remain later steps.
Next: Step 06 only with authorization.
