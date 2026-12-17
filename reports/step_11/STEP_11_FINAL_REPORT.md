# Step 11 Final Report — Routing and Automated Actions

**Implementation:** 100% of Step 11 scope implemented. **Acceptance:** Deterministic routing, v1 templates, simulated messaging/calendar, explicit slot selection, persistent action outcomes, cap/opt-out protections, replay idempotency, and offline workflow entry point are implemented and verified.

## Implementation and verification

- Routing is deterministic: HOT → consultation invitation; WARM → personalized follow-up; COLD → PARK; safety/low confidence → human review; opt-out/closed/booked → no action. Clarification is delivered without premature scoring.
- Simulated actions are recorded in the existing outbound-action ledger and activity history. Default message cap is three and counts failed attempts. Booking requires a persisted offered slot and explicit customer selection. Booking and confirmation outcomes are distinct; confirmation failure preserves the booking and replay does not create another one.
- Offline workflow CLI and explicit booking selection both ran successfully with FakeLLMClient and a temporary SQLite database. No live provider call, real message, or production calendar request was made by Codex.
- Final regression: **177 passed, 0 failed**, one existing Starlette/HTTPX TestClient deprecation warning. Ruff: **All checks passed**.
- User-reported live Gemini verification remains recorded separately: model `gemini-3.5-flash-lite`, prompt v1, 1,860.62 ms, 212 input, 301 output, 513 total tokens, valid Qualification. This was not executed by Codex during Step 11.

## Files

Created: `app/services/routing.py`, `app/services/message_templates.py`, `app/services/action_orchestration.py`, `app/services/automation_workflow.py`, `app/repositories/action_ledger.py`, `app/adapters/messaging/simulated.py`, `app/adapters/calendar/simulated.py`, `scripts/run_workflow.py`, Step 11 unit/integration tests, `docs/routing_and_actions.md`, and eight subtask reports.

Modified: domain status/state machine, qualification workflow replay terminal-state handling, contracts/state-machine docs, prior unit tests, project status/handoff/known issues/traceability/decisions.

## Bugs, contract changes, and assumptions

- Fixed persisted `ActionResult` hydration for SQLite naive timestamps by restoring UTC. Returned action identifiers now match durable ledger identifiers. Durable uniqueness reservations use savepoints so relevant conflicts do not leave a failed session.
- Added `LeadStatus.BOOKED` and allowed `SCORED -> BOOKED`; this additive domain contract change represents successful booking and prevents subsequent automated outreach.
- Three-message cap and counting failed attempts are engineering assumptions, not confirmed Prewise business policy. COLD nurture is disabled by default.

## Limitations and blockers

- Messaging and calendar adapters are simulated. Demo slots are fixed synthetic UTC values, not company availability. No production provider integration was added.
- SQLite writer serialization and adapter-local calendar locks do not provide production multi-process guarantees. Unique persisted slot keys prevent duplicate reservations in the shared database, but do not guarantee exactly-once external effects.
- A crash after adapter execution and before result acknowledgement can leave a PENDING action. Retry scheduling and reconciliation belong to Step 12.
- Templates are English-only; phrase/personalization safeguards are limited, with comprehensive privacy guardrails in Step 13. The existing Starlette/HTTPX warning remains non-blocking.
- No mandatory Step 11 blockers remain. No Git commit was attempted. Step 11 local work is uncommitted.

**Step 12 readiness:** Ready for authorization. Step 12 should address bounded retries, PENDING action recovery, and the external-effect acknowledgement window without replacing the Step 11 contracts.
