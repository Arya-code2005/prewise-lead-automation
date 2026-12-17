# 09.3 Clarification questions

Status: Complete.
Files changed: `app/services/qualification_policy.py`, `app/services/qualification_workflow.py`, tests and `docs/qualification.md`.
Implementation: Fixed prioritized templates ask no more than two fields per round; previously answered or asked fields are excluded. Questions are returned and stored as a deferred action; no messaging is performed.
Verification: Tests cover relevance, two-question cap, no repeat, complete lead with no question, and round exhaustion; 111 tests pass, Ruff passes.
Bugs/fixes: Human request detection was broadened to cover “connect me with a representative.”
Risks/assumptions: Templates are English-only and policy requires business validation.
Blockers: None for implementation.
Remaining: Translation/template approval can be handled as future product work.
Next action: No messaging delivery before its authorized step.
