# 10.3 — Deterministic scoring engine

**Status:** Implemented. **Verification:** Full suite 139 passed, 0 failed; Ruff passed.

`app/services/scoring_engine.py` accepts the existing `Qualification`, calculates the rubric v1 factor points, evidence-gated HOT eligibility, confidence heuristic, detailed reason, signals, and existing `ScoreResult`. No model client, network request, or domain contract change is involved. Repeat inputs produce equal results.

**Files:** scorer, rubric rules, unit and integration tests. **Risks/assumptions:** Heuristic vocabulary and evidence aliases are explicit and may need later tuning against an independent evaluation set. **Bugs/blockers:** None found; no domain contracts changed. **Next:** Independent evaluation remains for Steps 14–15.
