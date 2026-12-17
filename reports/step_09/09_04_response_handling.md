# 09.4 Clarification response handling

Status: Complete.
Files changed: `app/services/qualification_workflow.py`, `app/services/qualification_extraction.py`, `prompts/qualification_v2.txt`, tests and `docs/qualification.md`.
Implementation: A new event linked to an awaiting lead resumes extraction with prior qualification context. Null extraction preserves facts; evidence-supported corrections replace old values. `expire_no_response()` closes the window without scheduling.
Verification: Tests cover context, preserve, correction, deduplication, limit, and no-response behavior; full suite 111 passed and Ruff passed.
Bugs/fixes: Added per-event conditional claim and event replay handling so a repeated clarification event does not regenerate questions.
Risks/assumptions: Automatic response timing/scheduling is not implemented.
Blockers: None for Step 09.
Remaining: Process crash recovery for a committed `QUALIFICATION_IN_PROGRESS` event remains operational work.
Next action: Step 10 may consume QUALIFYING leads after separate authorization.
