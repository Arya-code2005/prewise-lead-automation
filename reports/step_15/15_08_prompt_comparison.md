# 15.8 Prompt Comparison

- **Status:** Partial comparison only.
- **Implementation:** Generated full partial report and a separate paired-case report that filters to completed case IDs shared by both variants and binds results to the workflow revision.
- **Files changed:** `evaluation/reporting.py`; `docs/evaluation_report.md`; `evaluation/results/prompt_comparison.json`; `evaluation/results/paired_case_comparison.json`; `evaluation/results/paired_case_comparison.md`.
- **Verification:** Paired live sample contains HOT-01 and HOT-02 only (n=2); the two prompts match on classification for these pilot cases. This is a descriptive, limited sample.
- **Bugs/risks:** Whole-run v1/v2 deltas are invalid with unequal coverage. The corrected deterministic opt-out audit is stored separately and not mixed into live prompt comparison. Retain v1 as default.
- **Blockers:** Gemini quota/rate limit.
- **Next action:** Resume both variants from the same case coverage; do not tune either prompt to ground truth.
