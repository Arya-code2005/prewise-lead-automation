# Step 15C continuation report

Implementation and offline execution are complete for the requested continuation. Live comparison remains PARTIAL. Final local preparation proceeded with that limitation disclosed.

## Preserved inputs and actual run

The 40-case dataset, both prompt files, schema and scoring weights are unchanged. Production workflow revision remains `1021fe45782411f32890894024cef39e5d7b0e190f1ef76b8fa3beb0a23174ce`. A sandbox DNS failure was recorded as one attempted pilot. A credential-free public network check outside the sandbox succeeded, followed by a successful one-attempt pilot. The case-major paired run then stopped at the first HTTP 429. No subsequent retry was made.

V1 completed 14 cases. V2 completed 13 with one incomplete case. Total corrected coverage is 27/80, or 33.75%, with 13 matched completed cases. Paired classification accuracy is 6/13 versus 5/13. Both HOT recalls are 5/8. Default v1 is retained. The shared ledger is 52/150 attempts used, leaving 98 internal attempts. Quota subtype/reset are unknown.

## Offline work and fix

Both prompt tags completed 40/40 fake workflow scenarios, totaling 80 executions. Separate duplicate and opt-out audits passed 4/4 each. The full offline run exposed missing safety-reporting fields on the evaluator-generated no-response timeout event. The fix and full-dataset regression preserve production rules and labels. No offline output is merged into live model-quality metrics.

## Artifacts and verification

Current live evidence is in `evaluation/results/continuation_dec18_live`, with separate fake and deterministic folders. Historical pre-fix and earlier corrected pilot artifacts remain unchanged, as confirmed by the release preservation check. `docs/evaluation_report.md` supplies current metrics, confusion matrices, failures and cost-component assumptions.

Final regression passed 259 tests in each of two Python 3.12 environments, zero failures, one existing warning. Ruff and dataset validation passed. No domain contract change or commit was made. Complete live evaluation remains the outstanding Step 15 outcome. Candidate review and later provider availability determine whether to resume within the existing shared budget.
