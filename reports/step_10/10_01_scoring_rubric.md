# 10.1 — Versioned scoring rubric

**Status:** Implemented, retrospective. **Verification:** Full suite 139 passed, 0 failed; Ruff passed.

Implemented rubric v1 with six deterministic factors totaling 10 points: need (0–3), timeline (0–2), budget clarity (0–2), decision authority (0–1), business context (0–1), and consultation intent (0–1). Unknown information earns zero; no minimum price or affordability assumption is applied. The rules are in `app/services/scoring_rubric.py`.

**Risks/assumptions:** Service relevance is inferred from the supplied need/category wording because no service catalogue contract exists. The scoring rules are a heuristic, not an evaluated model. **Bugs/blockers:** No mandatory blockers identified. **Remaining/next:** Evaluation against an independent dataset remains for Steps 14–15.
