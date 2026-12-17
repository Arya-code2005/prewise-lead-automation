# 14.2 Ground Truth — Retrospective

- **Status:** Manually annotated.
- **Files:** `evaluation/author_dataset.py`, `evaluation/datasets/lead_cases_v1.jsonl`, `docs/evaluation_methodology.md`.
- **Implementation:** Expected extraction, score ranges/classes, workflow outcome, rationale and action expectations are manually assigned in the frozen artifact; no runtime logic or provider generated labels.
- **Verification:** Validator checks required outcomes, score ranges and rationale presence; projection tests exclude labels.
- **Bugs/fixes:** Classification is null where workflow stops before classification.
- **Risks/assumptions:** Labels are synthetic rubric judgments, not empirical business outcomes.
- **Blockers:** None.
- **Remaining work:** Preserve the frozen hash during Step 15.
- **Next action:** Use only blinded `input` projection in any future model run.
