# Step 13B Final Report — Critical Safety and Opt-Out Fix

## Status

**Complete for offline implementation and verification.** Step 15 live evaluation remains partial and quota-blocked. No commit was attempted and Step 16 was not started.

## Root cause and fix

The original deterministic detector used a narrow phrase list. Its standalone `STOP` pattern required the entire message to be the stop token (with limited punctuation), so the WARM-07 synthetic inquiry ending in `... Please follow up next month. STOP` did not match the production check. The evaluation-only quarantine prevented extraction but did not demonstrate production enforcement. Other explicit variants, including “do not message me again,” were also absent.

`app/services/qualification_policy.py` now recognizes broader explicit unsubscribe, stop-contact/message/call, no-follow-up, remove-list and further-message requests, common contractions and punctuation/case variations, and representative Hinglish wording before extraction. It keeps ordinary negative statements such as “I don't have a budget right now” from matching. This remains deterministic heuristic phrase detection, not exhaustive multilingual understanding.

## Workflow and safety verification

- Positive phrase matrix exercised on WEBSITE and INSTAGRAM; negative cases were checked independently.
- Explicit opt-out exits before LLM extraction, clarification, qualification/scoring and routing actions. No follow-up, HOT invitation, COLD nurture, or new booking confirmation is started on that path.
- Pending/failed action regression confirms opt-out resolves/skips the action and a later retry returns `ERROR_ALREADY_RESOLVED`.
- Post-booking opt-out keeps the successful calendar booking and prior qualification/score, suppresses a failed pending confirmation, and preserves audit/activity history.
- Replaying the opt-out webhook returns `DUPLICATE_EVENT`, creates no action, and does not reactivate the lead.
- Safety audit persists `OPT_OUT` reason with masked contact data.
- Existing complaint, legal-threat, abuse, human-request, prompt-injection, unauthorized discount/booking, low-confidence, identity-conflict, message-cap, and redaction regressions remain included in the full suite; no unrelated production safety code was changed.

## Evaluation integrity

- Frozen dataset SHA-256: `74e0d35ec3c49792140da6f7c577dcc52482efa7f3d6102115d8ee2bf67044d2` (validated; unchanged).
- Original live evaluation revision: `a235651cfdbc5df8db056acb5b86ab31f9004b103eea3893fffb40ce1f2738bf`.
- Initial Step 15B correction revision: `b6dff1d706e358f50d00794819a4950c62f53f2f0491e047e19052a273235c57`.
- Step 13B final workflow revision: `1021fe45782411f32890894024cef39e5d7b0e190f1ef76b8fa3beb0a23174ce`.
- Final offline audit: WARM-07 and COLD-06, each tagged with v1 and v2 (4 rows); zero provider and LLM calls, each opt-out enforced, zero simulated actions. Results are stored in a revision-specific artifact and not merged into live prompt metrics or the earlier offline audit.
- No prompts, ground truth, dataset rows, rubric, or scoring weights changed. No Gemini calls were made.

## Verification

- Dataset validator: **PASS**, 40 cases and expected SHA-256.
- Full pytest: **257 passed, 0 failed**, one existing Starlette/HTTPX TestClient deprecation warning. The warning originates from Starlette's TestClient importing HTTPX; it is unrelated to opt-out behavior.
- Ruff: **All checks passed**.

## Changed files

- Production policy: `app/services/qualification_policy.py`.
- Tests: `tests/integration/test_guardrails_privacy.py`, `tests/integration/test_automation_workflow.py`.
- Offline evidence tool: `evaluation/offline_optout_audit.py`; new revision-specific output and manifest under `evaluation/results/`.
- Tracking: `docs/guardrails_and_privacy.md`, `docs/known_issues.md`, `docs/project_status.md`, `docs/agent_handoff.md`, `docs/requirements_traceability.md`, `docs/decisions.md`, `docs/evaluation_report.md`, and `reports/step_15/STEP_15_FINAL_REPORT.md`.
- No domain contract, schema, prompt or rubric changes.

## Remaining blockers and limits

- Step 15 still has only 19/80 completed live results from the preserved original run, with unequal v1/v2 coverage; the paired live sample is n=2. The offline safety audit does not count as live model evaluation.
- Provider attempt ledger remains at 22/150 consumed (128 remaining). Saved error metadata only identifies `rate_limit`; exact quota subtype, limit and retry delay are unavailable. No live request was made to diagnose quota.
- The opt-out phrase matcher is heuristic; exhaustive multilingual, typo and indirect wording coverage is not claimed.
- One existing Starlette/HTTPX deprecation warning remains.

Step 15 may resume only against a separate corrected-revision output directory when provider quota is available, using the existing persistent request ledger. Keep the original partial result files unchanged. Step 16 is not authorized.
