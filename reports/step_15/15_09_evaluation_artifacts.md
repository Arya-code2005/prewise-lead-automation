# 15.9 Evaluation Artifacts

- **Status:** Partial artifact set created.
- **Implementation:** Incremental case JSONL, metrics, full and paired comparison JSON/Markdown, CSV, run manifest, persistent ledger, corrected offline opt-out audit, and human-readable report.
- **Files changed:** `evaluation/reporting.py`; `evaluation/offline_optout_audit.py`; `evaluation/results/`; `docs/evaluation_report.md`.
- **Verification:** Original artifacts preserve `PARTIAL`, 22/150 request attempts, and quota stop reason. Separate corrected audit records 4 paired deterministic cases and zero provider calls. Cost remains unavailable.
- **Bugs/risks:** Full-run comparisons have unequal samples; paired report has n=2. Synthetic contact records remain local evaluation data.
- **Blockers:** Full completion awaits provider quota.
- **Next action:** Resume with the existing output directory and ledger; regenerate summary artifacts after completion.
