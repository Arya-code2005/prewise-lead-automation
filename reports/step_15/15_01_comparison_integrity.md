# 15.1 Comparison Integrity

- **Status:** Verified; dataset unchanged.
- **Implementation:** Revalidated 40-case v1.0.0 dataset, manifest, category counts and SHA-256 `74e0d35ec3c49792140da6f7c577dcc52482efa7f3d6102115d8ee2bf67044d2` before evaluation. Expected labels/rationales stay evaluator-side; v1/v2 retain same model, schema, rubric, workflow and isolated state.
- **Files changed:** None in frozen dataset or prompt files. Runner and evaluation results added.
- **Verification:** Dataset validator passed; tests check hash and leakage projection. Both live prompts used `gemini-3.5-flash-lite`.
- **Bugs/risks:** Partial run has unequal prompt coverage and cannot yield a final comparison.
- **Blockers:** Gemini quota/rate limit stopped full evaluation.
- **Next action:** Resume from existing results and request ledger when provider quota is available.
