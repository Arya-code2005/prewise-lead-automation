# Architecture Decisions

- Python target >=3.11, prefer 3.12.
- LLM extraction is separate from deterministic scoring and business rules.
- Pydantic domain contracts remain independent from persistence.
- SQLAlchemy 2.x ORM records are separate from Pydantic domain models.
- Repository operations flush but do not commit; caller owns atomic transaction boundaries. `session_scope` commits on success, rolls back on error, closes session.
- SQLite is the local default; `create_all` initialization is idempotent but is not a migration system.
- Qualification is stored as JSON-mode data and rehydrated through Pydantic JSON validation; score fields/signals/rubric are stored separately.
- Narrow audit/error credential redaction is a persistence safeguard, not complete privacy protection.
- Unique outbound action rows do not provide exactly-once external delivery.
- SQLite is selected for local use; concurrent writes serialize.

- State changes use a status-conditional SQL update and activity insertion in the caller transaction; duplicate same-status requests are no-ops.
- CLOSED permits only OPTED_OUT to preserve a later opt-out request; CLOSED and HANDED_OVER are excluded from automation.

- Step 05 stores validated inbound payload fields as JSON on webhook events through an additive migration; previous records receive an empty JSON object.
- Capture routes use simulated source contracts; authentication/signature validation is deferred until a production integration is authorized.

- Step 06 uses a fixed UUID5 namespace and source plus internal event ID for a stable candidate lead ID; it is not a deduplication key across events/channels.
- Unprefixed phone numbers are retained as digits without assuming a default country.

- Identity conflicts are retained as captured webhook events with an explicit human-review marker, rather than merging or mutating either CRM lead.

- Gemini uses the existing `generateContent` REST adapter with `x-goog-api-key`; credentials remain in headers and are never included in returned errors. A real provider failure does not switch to fake output.
- Gemini response schema is derived from Qualification and sent in `generationConfig.responseJsonSchema`; the older `responseSchema` field is deprecated in the API reference. Local refs are inlined, optional unions encoded as nullable type arrays, and Decimal budget represented as a string to avoid JSON floating-point precision loss. Pydantic remains the authoritative validator.
- Provider failures use bounded service retry/repair; authentication errors are terminal. Live provider verification requires a separately authorized API call.

- Qualification uses two caller-owned transactions around extraction: claim/transition first, external LLM call with no DB write transaction, then status recheck and atomic apply.
- Need, budget, timeline and decision-maker completeness is an engineering assumption pending product approval; no official Prewise policy was supplied.
- Clarification templates are deterministic, English-only and capped at two questions per round; the default limit is two rounds, configurable through QUALIFICATION_MAX_CLARIFICATION_ROUNDS. No external delivery or scheduler is included.
- A clarification response can replace a prior fact only when the new extraction provides evidence for that field; null extraction preserves prior knowledge. Qualification snapshots are retained in activity history without changing domain/database contracts.
- Complete and exhausted leads remain QUALIFYING for Step 10; Step 09 never assigns a score. Extraction failures and sensitive events require human review; opt-out sets the opt-out flag and status.

- Step 10 scoring uses deterministic rubric `v1`, returning the existing `ScoreResult` contract. HOT requires a specific actionable need, evidenced near-term intent, and explicit budget or confirmed authority; otherwise a raw HOT score is conservatively WARM.
- Confidence is an evidence-quality heuristic (0.35 base, 0.35 completeness, 0.30 evidence coverage, uncertainty/conflict deductions), not a probability. Confidence at or below 0.65 sets a human-review flag for downstream routing.
- Score persistence, eligible QUALIFYING-to-SCORED transition, and scoring activity share one `session_scope` transaction. Qualification SHA-256 digest prevents duplicate scoring activity for an unchanged qualification and supports justified rescoring after a changed snapshot.
- `qualification_v1` stays the default extraction prompt. `qualification_v2` is retained for Step 15 evaluation only; Step 10 does not alter extraction prompts.

- Step 11 routing is deterministic and consumes persisted qualification/score facts; safety and protected status checks precede classification.
- Step 11 message template version is v1. The default per-lead customer-visible message cap is three, including failed attempts; this is an engineering assumption until Prewise confirms policy. Cold nurture is disabled by default.
- Step 11 messaging and calendar adapters are simulation-only. Durable outbound-action idempotency keys and slot reservations use the existing outbound_actions table; adapter calls execute outside database write transactions.
- An explicit customer slot selection is required before booking. Booking success is represented by an additive `BOOKED` lead status; confirmation delivery remains a separate action result. This extends the prior domain enum/state graph because no booked status existed.
- Simulated slots are static UTC examples. SQLite and the adapter's in-process lock do not provide production multi-process calendar guarantees. A crash between simulated side effect and database acknowledgement remains for Step 12.
- User-reported Gemini smoke verification: `gemini-3.5-flash-lite`, prompt v1, 1,860.62 ms, 212 input/301 output/513 total tokens, valid Qualification. Automated tests continue to use FakeLLMClient only.

- Step 12 retries classify known failures and default to at most three total attempts with full-jitter exponential backoff (1-second initial delay, 30-second maximum). Attempt count is clamped to three. Long Retry-After values are persisted for explicit later recovery; adapter-level retries remain disabled to avoid retry amplification.
- Step 12 recovery is operator-triggered through `scripts/recover.py`; no worker or scheduler is introduced. Unknown PENDING action outcomes are escalated for human review. Retry uses the existing action ID and idempotency key and rechecks status, opt-out, eligibility, attempt budget, and message cap.
- Booking and confirmation are separate actions. A confirmation retry on BOOKED preserves booking and BOOKED status and cannot initiate another booking. Post-booking opt-out remains valid.
- Step 12 adds webhook processing timestamp and error-queue action/recovery metadata using idempotent additive SQLite initialization. Domain/Pydantic contracts remain unchanged. SQLite concurrency, crash-window, simulator, and limited sanitization caveats are documented in `docs/reliability_and_recovery.md`.
- Step 13 keeps `qualification_v1` unchanged and makes it Gemini `systemInstruction`; captured customer/form text stays in the user content and is explicitly untrusted. Deterministic pre-extraction checks and validated post-extraction signals both apply; this remains heuristic, not a prompt-injection guarantee.
- Step 13 uses one recursive field-aware redaction utility at audit/error persistence boundaries; CRM contact storage remains operational data. Internal lead/event/action UUIDs are retained for correlation, while customer names/contact/identifiers and common secret patterns are masked in audit copies.
- Step 13 review reasons use the existing error queue. Opt-out atomically stops pending/failed outbound work and resolves retries while preserving successful bookings. Existing BOOKED confirmation recovery, message cap and action idempotency remain.
- Step 13 audit extends the existing `audit_logs` table additively with `metadata_json`; qualification, scoring, routing, action, safety and recovery records use caller-owned transaction boundaries. Local audit is not tamper-evident or a compliance certification.
- Step 14 freezes rubric-based synthetic labels in `evaluation/datasets/lead_cases_v1.jsonl`; no runtime scoring, routing, FakeLLMClient, or Gemini output generates labels. The manifest SHA-256 is the dataset identity and must change with any edited record.
- Step 14 evaluator input is restricted to the record's `input` conversation events. Expected labels/rationales and workflow setup remain evaluator-side. The four replay cases are excluded from independent classification denominators.
- DUP-02/03 use evaluation-only CRM-layer identity fixtures because Instagram raw capture does not accept email or phone; this fixture does not change or extend production contracts.
- Step 14 performs no live model evaluation. `qualification_v1` and `qualification_v2` remain unchanged; comparison requires the frozen dataset and isolated state per run.
