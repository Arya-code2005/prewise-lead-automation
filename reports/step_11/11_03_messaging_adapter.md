# 11.3 — Simulated messaging adapter

**Status:** Complete. **Files:** `app/adapters/messaging/simulated.py`, `app/repositories/action_ledger.py`, `app/services/action_orchestration.py`, adapter/workflow tests.

Local-only adapter validates message and recipient, supports deterministic failure mode, returns `ActionResult`, and derives a stable simulated reference from the idempotency key. Orchestration durably reserves the action and reuses persisted outcomes across replays/restarts; no real channel is contacted.

**Verification:** Adapter success/failure/idempotency, persisted replay, cap, opt-out recheck, and failed warm delivery tests passed; Ruff passed. **Fixes:** SQLite-hydrated timestamps now regain UTC before ActionResult validation; reservation uniqueness uses savepoints. **Assumptions:** A failed attempt counts toward the cap. **Limitations:** Crash after simulated delivery but before acknowledgement leaves PENDING for Step 12; no actual provider delivery guarantee. **Contract changes:** None. **Blockers:** None. **Next:** Step 12 retry/reconciliation design.
