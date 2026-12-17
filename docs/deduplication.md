# Identity Resolution and Webhook Idempotency

Identity precedence: exact normalized email (global), explicitly international phone (global), and Instagram username/sender ID within the Instagram namespace. Names, company, location and message similarity never match. Unprefixed phones are treated as ambiguous and not registered as globally unique. If incoming identifiers point to more than one lead, resolution returns IDENTITY_CONFLICT without merging. Existing populated contact fields are not overwritten; missing fields may be enriched.

Webhook uniqueness is `(source, external_source_event_id)`. Missing IDs may repeat. Capture endpoint replay with same source and external ID remains HTTP 409; repeated internal event resolution returns DUPLICATE_EVENT and reuses its linked lead without another activity. Same external IDs from different sources are independent. Payload conflicts are not overwritten.

Identity resolution uses the caller transaction for CRM row, identities, event linkage, and capture activity. Unique constraints are the final race guard; SQLite write concurrency remains limited. No external actions occur and this does not guarantee exactly-once delivery. Leads are initially NEW; this step does not reactivate CLOSED, HANDED_OVER, or OPTED_OUT leads. Event status IDENTITY_RESOLVED means attached to a CRM lead, not fully qualified/scored/routed. Conflict events remain captured and unlinked for later human resolution.

Assumption: channel sender IDs are scoped by source; exact matching only. CRM creation/association is not fuzzy and no LLM is involved.


Identity conflicts are persisted by setting the event status to `IDENTITY_CONFLICT` and recording `HUMAN_REVIEW_REQUIRED` in its error detail. Reprocessing returns the conflict outcome without creating review activity or a lead. Existing protected statuses and qualification/scoring data remain untouched.


On a lead identity unique violation, resolution rolls back all work, retries once in a fresh transaction, reloads the captured event and identities, then resolves again. Only errors identifying the lead identity unique constraint are retried; unrelated integrity failures propagate. Capture persistence is committed before resolution so the event survives rollback. Simultaneous-writer stress behavior is not claimed; SQLite serializes writers.
