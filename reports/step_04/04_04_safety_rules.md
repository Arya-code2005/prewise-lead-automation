# 04.4 Safety rules

Status: COMPLETE.
Files changed: `app/domain/state_machine.py`, `app/services/lead_transition.py`, state-machine tests, `docs/state_machine.md`.
Implementation: Opt-out, closed and handed-over automation exclusions implemented; no external side effects.
Verification: full suite 37 passed, 0 failed, one Starlette deprecation warning; Ruff passed.
Bugs/fixes: none found during Step 04.
Risks/assumptions: caller owns transaction; SQLite writes serialize; duplicate transition is no-op.
Blockers: none known.
Remaining work: none for Step 04.
Contract changes: none.
Next action: proceed only when Step 05 is authorized.
