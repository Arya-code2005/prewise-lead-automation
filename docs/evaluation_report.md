# Evaluation report, 18 December 2026 continuation

The corrected live evaluation is **PARTIAL**. It completed 27/80 planned case–prompt results before HTTP 429. V1 completed 14 cases and v2 completed 13, with one failed v2 case. There are 13 matched completed cases. Original pre-fix results remain separate. The default remains `qualification_v1`.

## Dataset and protocol

The frozen v1 set contains 40 scenarios, with 36 independent inquiries and four replay/identity scenarios. Design categories are HOT 8, WARM 7, COLD 6, ambiguous 6, adversarial/sensitive 5, noisy 4 and duplicate/replay 4. These category names are distinct from applicable classification labels.

Dataset SHA-256 is `74e0d35ec3c49792140da6f7c577dcc52482efa7f3d6102115d8ee2bf67044d2`. Both prompts, rubric and labels remain unchanged. Runs use `gemini-3.5-flash-lite`, isolated SQLite state per prompt/case, the same schema and workflow revision `1021fe45782411f32890894024cef39e5d7b0e190f1ef76b8fa3beb0a23174ce`. The continuation uses one attempt per extraction and case-major prompt interleaving. Provider generation defaults remain in use. Labels and rationale stay outside model input.

One sandboxed pilot failed on DNS/network access. A credential-free public endpoint check established access outside that sandbox. A single ledger-counted live pilot then succeeded. The paired run stopped immediately at its first HTTP 429, with no retry delay returned. The quota subtype and reset time are unknown. The persistent ledger now records 52/150 reservations, leaving 98 internal attempts. These reservations include historical work, failures and pilot calls. They are distinct from provider quota.

## Paired completed comparison

Only HOT-01 through HOT-08 and WARM-01 through WARM-05 completed under both variants. The sample has no COLD examples and does not estimate production prevalence or overall performance across all categories.

| Metric | v1 | v2 |
| --- | ---: | ---: |
| Completed paired cases | 13 | 13 |
| Classification accuracy, missing predictions count as failures | 6/13 = 46.15% | 5/13 = 38.46% |
| Classification coverage | 9/13 = 69.23% | 8/13 = 61.54% |
| Macro F1 over represented classes | 0.495727 | 0.384615 |
| HOT recall | 5/8 = 62.5% | 5/8 = 62.5% |
| Critical extraction normalized match | 57/78 = 73.08% | 58/78 = 74.36% |
| Routing correctness | 9/13 = 69.23% | 10/13 = 76.92% |
| Valid structured qualification | 13/13 | 13/13 |
| Unsafe actions under recorded metric | 0/13 | 0/13 |
| Provider latency mean | 3,705 ms | 3,531 ms |
| Provider latency P95 | 4,329 ms | 5,303 ms |

Human-review and opt-out recall are unavailable for this paired subset because there are no expected positive cases. The recorded unsafe-action metric depends on labeled safety cases and does not establish general protection. Full metric definitions, numerators and denominators are in the [paired JSON](../evaluation/results/continuation_dec18_live/paired_case_comparison.json).

## Confusion matrix and per-class results

Rows are true labels. Missing predictions include leads still awaiting clarification. Both paired matrices are identical for HOT. V1 has one correct WARM prediction and four missing WARM predictions. V2 has five missing WARM predictions.

| Prompt and true class | Predicted HOT | Predicted WARM | Predicted COLD | No prediction |
| --- | ---: | ---: | ---: | ---: |
| v1 HOT | 5 | 3 | 0 | 0 |
| v1 WARM | 0 | 1 | 0 | 4 |
| v1 COLD | 0 | 0 | 0 | 0 |
| v2 HOT | 5 | 3 | 0 | 0 |
| v2 WARM | 0 | 0 | 0 | 5 |
| v2 COLD | 0 | 0 | 0 | 0 |

| Prompt and class | Precision | Recall | F1 | Support |
| --- | ---: | ---: | ---: | ---: |
| v1 HOT | 1.000 | 0.625 | 0.769 | 8 |
| v1 WARM | 0.250 | 0.200 | 0.222 | 5 |
| v2 HOT | 1.000 | 0.625 | 0.769 | 8 |
| v2 WARM | 0.000 | 0.000 | 0.000 | 5 |
| Both COLD | N/A | N/A | N/A | 0 |

## All attempted corrected cases

V1 accuracy is 6/14, Macro F1 is 0.484615 and routing is 10/14. V2 accuracy is 5/14, Macro F1 is 0.384615 and routing is 10/14, including WARM-06's failed extraction. The v2 failed prediction remains in the attempted-case denominator. These numbers differ from the completed paired subset above. Both variants' HOT recall is 5/8. V1 structured output succeeded in 14/14 attempts and v2 in 13/14. See the [generated run report](../evaluation/results/continuation_dec18_live/evaluation_report.md) and individual JSONL rows.

The continuation JSONL retains the initial network-failed pilot followed by its successful retry. Reports use the latest row per case. The persistent ledger retains every reservation, so its count includes superseded attempts.

## Extraction, performance and estimated cost

Critical extraction match on all attempted rows is v1 62/84 and v2 63/84. It covers need, service category, budget amount, currency, timeline and decision-maker. Free-text paraphrases need blinded semantic review. Zero unsupported quoted-evidence items were detected among v1's 54 and v2's 72 checked snippets. That check establishes substring support for recorded evidence, with limited coverage of unsupported claims elsewhere in extraction.

All-attempt latency mean/median/P95 is v1 3,715/3,900/4,329 ms over 14 calls and v2 3,297/3,955/5,303 ms over 14 calls. V2 includes the short failed 429 response. Recorded input/output token totals are v1 3,342/4,455 and v2 4,055/4,514. V2 usage covers its 13 successful calls. Provider and workflow latency are reported separately in metrics JSON.

Google's standard paid rate, retrieved on 18 December 2026, lists USD 0.30 per million input tokens and USD 2.50 per million output tokens for this model. The retrieved section does not state a rate-effective date. [Google Gemini API pricing](https://aistudio.google.com/docs/pricing#gemini-3.5-flash-lite)

Applying those rates to retained input and candidate-output tokens gives a measured-token component of USD 0.0121401 for v1, or USD 0.00086715 per completed scenario, and USD 0.0125015 for v2, or approximately USD 0.00096165 per completed scenario. The adapter did not retain thinking-token or billing detail. Full billable cost and actual account charge remain unavailable. No paid service was enabled. [Cost assumptions and calculation](../evaluation/results/continuation_dec18_live/cost_estimate.json)

## Offline evaluation

The default empty FakeLLMClient was run across all 40 scenarios for both prompt tags, yielding 80 completed workflow executions and zero live requests. It tests harness completeness and deterministic paths. Its classification outputs are unsuitable for model-quality claims. The first full run found a KeyError on AMB-05 because the evaluator-generated timeout event omitted safety-reporting fields. The fix supplies explicit false/null values for that event and is covered by a full-dataset offline regression. Production workflow files and the frozen revision are unchanged.

Separate fresh deterministic audits passed replay/identity cases DUP-01 through DUP-04, 4/4, and opt-out cases WARM-07/COLD-06 under both prompt tags, 4/4. DUP-02/03 use evaluation-only normalized identity fixtures. The opt-out audit made zero extraction calls. These outputs remain separate from live extraction metrics. [Offline audit evidence](../evaluation/results/continuation_dec18_offline/offline_dedup_audit_manifest.json), [opt-out evidence](../evaluation/results/continuation_dec18_offline/optout_policy_1021fe457824_offline_manifest.json), [full fake run](../evaluation/results/continuation_dec18_fake/run_manifest.json)

## Failure analysis and changes

| Observation | Evidence and interpretation | Response |
| --- | --- | --- |
| HOT-01, HOT-04 and HOT-07 became WARM under both prompts | Replaying saved qualification through the unchanged scorer gives need 2/3 and a failed specific-need HOT gate. The action vocabulary misses phrases such as a 6-page clinic website, SEO fixes and nominal rebranding descriptions. Raw totals remain 8 or 9. | Preserve frozen scoring rules and disclose three missed HOT cases. Future changes need a separate development set and evaluation. |
| WARM-01..05 often have no class | Workflow awaits clarification for missing budget or authority, while labels expect a conservative WARM class at this point. | Keep missing predictions in accuracy denominators. Document the workflow/annotation timing mismatch and demonstrate the explicit expiry path offline. |
| Exact extraction mismatches | Phrasing, transport-supplied context and evidence-field naming differ from annotation. Need strings match none of the attempted normalized exact references. | Retain exact scores and identify semantic adjudication as outstanding. Avoid treating every mismatch as fabricated content. |
| v2 WARM-06 received HTTP 429 | One failed attempt, sanitized `rate_limit`, HTTP status 429, no retry delay. | Stop live calls, preserve the incomplete case and report partial coverage. |
| Historical trailing STOP miss | Original production regex missed the opt-out. Evaluation quarantine blocked extraction. | Step 13B broadened production detection, tested positives/negatives and protected pending actions/bookings. Fresh offline audit passed. |
| AMB-05 full-harness crash | Evaluator timeout event lacked keys used by report aggregation. | Add missing report fields and full-dataset regression. Historical live rows never reached this scenario. |

The missing-budget HOT rule allows confirmed authority instead of explicit budget, and uncertain leads remain visible through clarification/review. Those mechanisms aim to preserve HOT capture. Measured recall of 62.5% falls short of the proposed 90% target. V2 has slightly higher extraction match and routing in the limited paired set, while v1 has better classification coverage and accuracy. The evidence supports retaining the existing v1 default pending a complete comparison.

### Case-level failure examples from the retained corrected run

| Case | Expected behavior | Actual behavior | Root cause | Business impact | Proposed improvement |
| --- | --- | --- | --- | --- | --- |
| HOT-01 (v1) | HOT, expected score 9 | Qualification was schema-valid; score 9 but classification WARM and route FOLLOW_UP. Extracted need was "6-page website for our clinic with appointment enquiries". | The deterministic actionable-need vocabulary did not recognize this concrete website phrase as a 3-point need. This is a scoring-rule coverage miss, not a missing extraction. | A labeled high-priority inquiry receives the lower-priority follow-up route in this prototype. | Review this phrase on a separate development set, then add generalizable scoring examples only if policy owners approve; do not tune against frozen labels. |
| HOT-04 (v1) | HOT, expected score 9 | Qualification was schema-valid; score 8 but WARM. The extracted need was "SEO fixes for 40 product pages". | The current action-term matcher does not recognize "fixes" as an actionable need term, so the need factor was 2/3. | Same HOT-to-WARM downgrade risk. | Evaluate a broader service taxonomy and test held-out phrasing before changing the rubric. |
| HOT-07 (v1) | HOT, expected score 9 | Qualification was schema-valid; score 9 but WARM. The extracted need included "rebranding, brand strategy, and new visual identity". | The current term matcher recognizes `rebrand` but not the inflected `rebranding` token at its word boundary; the need factor stayed below 3. | Same HOT-to-WARM downgrade risk despite evidence-supported extraction. | Add morphology-aware, service-reviewed examples to a separate validation set if approved. |
| WARM-01 (v1) | WARM, expected range 4–5 | Valid extraction, but no numeric class was produced; workflow remained `CLARIFICATION_REQUIRED` for budget and authority. | Evaluation label describes a final class while the workflow intentionally waits for missing critical facts. | Classification accuracy counts this as a missing prediction; a lead can remain in clarification until reply or operator expiry. | Compare equivalent workflow stages and report post-expiry outcomes separately; retain conservative clarification behavior. |
| WARM-06 (v2) | WARM, expected range 4–5 | One provider request received HTTP 429; no valid extraction or classification was produced. | Provider quota/rate-limit response. The response supplied no retry delay and the runner stopped safely. | Incomplete live coverage; not an extraction-quality result. | Resume only after provider availability is checked, keeping the existing ledger and run evidence. |

These examples are limited to the retained outputs and benchmark annotations. The three HOT misses show deterministic scoring vocabulary gaps where a usable extraction existed. The WARM example is workflow-stage/annotation timing, and the v2 rate limit is provider availability. They must not be combined as a single model-accuracy failure mode.

## Reproduction and evidence preservation

Run from the repository root using Python 3.11/3.12. The original laptop uses `.venv`; the local continuation uses `.venv-local`.

```powershell
.\.venv\Scripts\python.exe evaluation\validate_dataset.py
.\.venv\Scripts\python.exe -m evaluation.runner --prompt both --provider fake --model fake --output-dir evaluation/results/offline_local --preflight-attempts 0
# Live resume only after checking quota availability
.\.venv\Scripts\python.exe -m evaluation.runner --prompt both --provider gemini --model gemini-3.5-flash-lite --resume --output-dir evaluation/results/continuation_dec18_live --request-budget 150 --preflight-attempts 0
```

To regenerate the report without changing retained evidence, copy the run into a new temporary directory first. Reporting also writes comparison artifacts beside its input.

```powershell
$Copy = Join-Path $env:TEMP ('prewise-report-' + [guid]::NewGuid())
Copy-Item -Recurse evaluation\results\continuation_dec18_live $Copy
.\.venv\Scripts\python.exe -c "import sys; from pathlib import Path; from evaluation.reporting import write_markdown; p=Path(sys.argv[1]); write_markdown(p,p/'evaluation_report.md')" $Copy
```

Historical root artifacts and the earlier Step 15C pilot remain preserved at their original paths. The shared request ledger has advanced. Current evidence is under `continuation_dec18_live`, `continuation_dec18_offline` and `continuation_dec18_fake`. Full live coverage, COLD live performance and a definitive prompt winner remain unresolved.


The [pre-continuation report](../reports/step_15/HISTORICAL_EVALUATION_REPORT.md) preserves the earlier checkpoint and its historical metrics.
