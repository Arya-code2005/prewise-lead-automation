# 10.2 — Classification and confidence

**Status:** Implemented, retrospective. **Verification:** Full suite 139 passed, 0 failed; Ruff passed.

`app/services/scoring_engine.py` applies COLD 0–3, WARM 4–6, HOT 7–10, then conservatively overrides HOT to WARM unless need is specific/actionable (3/3), timeline is near-term (2/2) with a timeline/urgency evidence item, and either budget is explicit (2/2) or authority is confirmed (1/1). The reason and signals report factor points, eligibility, and override.

Confidence is a deterministic evidence-quality heuristic: 0.35 base + 0.35 completeness coverage + 0.30 evidence coverage, reduced for uncertainty flags and explicit source/field conflicts, then clamped to [0,1]. At or below 0.65 requires human review. It is not a calibrated probability. **Bugs/blockers:** None found in verification. **Risks/next:** Heuristic weights need evaluation data in Steps 14–15; preserve low-confidence handling for routing in Step 11.
