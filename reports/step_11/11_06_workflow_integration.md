# 11.6 — End-to-end workflow connection

**Status:** Implemented. **Files:** `app/services/automation_workflow.py`, `scripts/run_workflow.py`, workflow integration tests, `docs/routing_and_actions.md`.

`process_event(event_id)` connects persisted capture through normalization, identity resolution, qualification/clarification, deterministic scoring, routing, and local simulated actions. Slot selection is a separate explicit service operation. The CLI offers offline fake scenarios and can use configured Gemini through the same workflow without fallback.

**Verification:** Isolated-DB HOT, WARM, COLD, clarification, sensitive/human, replay, simulated booking, and CLI fake HOT flow passed. **Bugs/fixes:** Qualification exhausted state is terminal for replays; action results hydrate UTC. **Assumptions:** Fixed synthetic fake responses are only demo inputs. **Limitations:** Gemini path is wired, not re-invoked in Step 11; CLI is local-only. **Contract change:** Additive BOOKED status. **Blockers:** None. **Next:** Step 12 reliability.
