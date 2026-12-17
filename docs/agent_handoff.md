# Agent Handoff

- **Current step:** Step 12 reliability and recovery implementation is complete. Do not start Step 13 without authorization.
- **Checkpoint:** User supplied base checkpoint `43b3722`, branch `main`. Step 12 changes are local and uncommitted; no commit was attempted.
- **Verification:** Codex ran `.venv\Scripts\python.exe -m pytest -v`: 190 passed, 0 failed, 1 existing Starlette/HTTPX TestClient warning; Ruff passed. Tests use fake providers, simulated adapters and temporary SQLite databases. No live provider call or real message/booking was made.
- **Step 11:** Deterministic safety-first routing, v1 templates, persistent action ledger, message cap, opt-out recheck, simulated messaging/calendar, explicit slot selection, booking/confirmation distinction, and capture-to-action service/CLI are in place. COLD parks by default.
- **Contract change:** Added `LeadStatus.BOOKED` and SCORED-to-BOOKED transition because the prior state graph had no booked state. BOOKED prevents later automated outreach.
- **Engineering assumption:** `MAX_AUTOMATED_MESSAGES_PER_LEAD` defaults to 3 and counts failed attempts; business approval is not recorded.
- **User-verified Gemini smoke result:** `gemini-3.5-flash-lite`, prompt v1, 1,860.62 ms, 212 input/301 output/513 total tokens, valid Qualification. This is user-provided and not part of Codex tests. `qualification_v1` remains default; `qualification_v2` remains reserved for Step 15.
- **Step 12:** Shared retry policy classifies failures and provides bounded jittered backoff; LLM retries stay in the extraction service; long Retry-After is deferred; error queue supports bounded manual recovery; retries preserve outbound action IDs/idempotency keys and recheck opt-out/status/cap; unknown PENDING results go to human review; stale qualification recovery is explicit.
- **CLI:** See `docs/reliability_and_recovery.md`; commands support list, inspect, retry, bounded batch/dry-run, stale qualification, pending-action escalation, and synthetic retry demos.
- **Contracts:** No domain contract change. Additive event/error queue persistence fields are initialized through SQLite's idempotent additive migration.
- **Known limitations:** Messaging/calendar remain simulations; no scheduler; SQLite write contention limits concurrency claims; crash after side effect before acknowledgement may need human review; exactly-once external delivery is not claimed; error sanitization remains limited until Step 13; one Starlette/HTTPX warning remains.
- **Next action:** Step 12 final report is at `reports/step_12/STEP_12_FINAL_REPORT.md`. Step 13 remains unstarted and unauthorized.
