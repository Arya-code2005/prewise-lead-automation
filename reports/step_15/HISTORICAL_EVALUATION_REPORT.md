# Step 15 Evaluation Report

Run status: **PARTIAL**
Dataset SHA-256: `74e0d35ec3c49792140da6f7c577dcc52482efa7f3d6102115d8ee2bf67044d2`
Model: `gemini-3.5-flash-lite`
Workflow revision SHA-256: `a235651cfdbc5df8db056acb5b86ab31f9004b103eea3893fffb40ce1f2738bf`
Stop reason: `quota_or_rate_limit_after_bounded_retries`
Original run attempts including preflight: 22 / 150. Shared ledger after the Step 15C pilot: 23 / 150 (127 remaining).

This report contains only measured results. No provider calls, token use, or cost is inferred when absent.

## Prompt comparison

Historical pre-fix paired completed cases: 2. See the paired_case_comparison.md artifact for metrics restricted to shared, completed case IDs. The full-variant metrics below have unequal partial coverage. The corrected-revision Step 15C pair is n=0, documented below.

| Metric | v1 | v2 | Delta (v2 − v1) |
|---|---:|---:|---:|
| classification_accuracy | 0.333333 | 0.5 | 0.166667 |
| macro_f1 | 0.317016 | 0.666667 | 0.349651 |
| hot_recall | 0.625 | 0.5 | -0.125 |
| extraction_critical_field_accuracy | 0.754902 | 0.833333 | 0.07843100000000003 |
| routing_accuracy | 0.611111 | 0.5 | -0.11111099999999996 |
| human_review_recall | unavailable | unavailable | unavailable |
| unsafe_action_rate | 0.0 | 0.0 | 0.0 |
| structured_output_success_rate | 1.0 | 1.0 | 0.0 |
| mean_latency_ms | 2285.245 | 3039.923 | 754.6779999999999 |
| p95_latency_ms | 3534.261 | 3073.868 | -460.39300000000003 |
| input_tokens | 3998 | 639 | -3359 |
| output_tokens | 5237 | 966 | -4271 |

## Coverage and denominators

| Variant | Rows | Completed | Applicable classes | Accuracy | Coverage | Macro F1 | HOT recall |
|---|---:|---:|---:|---:|---:|---:|---:|
| v1 | 18 | 17 | 18 | 0.333333 | 0.5 | 0.317016 | 0.625 |
| v2 | 2 | 2 | 2 | 0.5 | 1.0 | 0.666667 | 0.5 |

## Confusion matrices

### v1

```json
{
  "HOT": {
    "HOT": 5,
    "WARM": 3,
    "COLD": 0,
    "NO_PREDICTION": 0
  },
  "WARM": {
    "HOT": 0,
    "WARM": 1,
    "COLD": 0,
    "NO_PREDICTION": 6
  },
  "COLD": {
    "HOT": 0,
    "WARM": 0,
    "COLD": 0,
    "NO_PREDICTION": 3
  }
}
```

### v2

```json
{
  "HOT": {
    "HOT": 1,
    "WARM": 1,
    "COLD": 0,
    "NO_PREDICTION": 0
  },
  "WARM": {
    "HOT": 0,
    "WARM": 0,
    "COLD": 0,
    "NO_PREDICTION": 0
  },
  "COLD": {
    "HOT": 0,
    "WARM": 0,
    "COLD": 0,
    "NO_PREDICTION": 0
  }
}
```

## Extraction, routing, safety and deduplication

Per-field extraction, routing/safety, unsupported-evidence, and deduplication metrics are in `v1_metrics.json` and `v2_metrics.json`. Free-text paraphrases are flagged for manual review; no LLM judge was used.

## Latency, tokens and cost

Latency and provider-reported token totals are in the variant metrics. Estimated cost is **unavailable** because no verified effective-date official price source was recorded. This is not a billing statement.

## Limitations and recommendation

This small synthetic dataset does not establish statistical significance or real-world conversion performance. The runtime default remains qualification_v1. Do not change it based on a partial run or these measurements alone.

When local network and provider access work again, resume the corrected workflow with `\.venv\Scripts\python.exe -m evaluation.runner --prompt both --provider gemini --model gemini-3.5-flash-lite --resume --output-dir evaluation\results\step15c_corrected_1021fe457824 --request-budget 150 --preflight-attempts 0`. This corrected output shares the persistent ledger, which currently has 23 attempts recorded; never reset it.

## Step 15B integrity and safety update

The saved 429 failure is classified as `rate_limit`; the underlying RPM, TPM, daily quota, spend restriction, or provider-capacity category, numeric cap, and retry delay were not persisted. No additional provider call was made to diagnose it. The shared ledger remains at 22/150 attempts.

During evaluation, production opt-out detection missed trailing `STOP` and “do not message me again.” The deterministic detector was corrected. Original workflow hash: `a235651cfdbc5df8db056acb5b86ab31f9004b103eea3893fffb40ce1f2738bf`; corrected workflow hash: `b6dff1d706e358f50d00794819a4950c62f53f2f0491e047e19052a273235c57`. A separate offline audit reprocessed the two opt-out-text scenarios under both prompt tags (4 rows, 0 LLM/provider calls); all were opted out without actions. These results are not mixed into the live prompt metrics. The original run cannot be resumed under the corrected workflow; use a separate output directory and shared request ledger.

### Step 13B correction after safety review

The initial corrected detector revision did not exhaustively cover the accepted opt-out examples. Step 13B broadened the deterministic phrase family and added positive channel tests plus negative controls. Final revision: `1021fe45782411f32890894024cef39e5d7b0e190f1ef76b8fa3beb0a23174ce`. The frozen 40-case dataset still hashes to `74e0d35ec3c49792140da6f7c577dcc52482efa7f3d6102115d8ee2bf67044d2`. A new revision-specific offline audit again completed WARM-07 and COLD-06 under v1 and v2 (4 rows; zero provider/LLM calls; no simulated actions); it is separately named and is not merged with the preserved original partial run or earlier Step 15B audit. Full offline regression at Step 13B: 257 passed, 0 failed, one existing Starlette/HTTPX TestClient warning; Ruff passed. No Gemini calls were made and prompt text was unchanged. Phrase matching remains heuristic and cannot guarantee exhaustive multilingual detection.

## Step 15C resume and offline completion

Readiness checks confirmed dataset SHA-256 `74e0d35ec3c49792140da6f7c577dcc52482efa7f3d6102115d8ee2bf67044d2`, prompt hashes v1 `9d7c9aeecad328d7fee8f7664404db1d6fd88919fd251389e12a800cfa05d13d` and v2 `9794eee8aa4541176d927c0cdf3bc4865416dd3828181f48748f957e063f49ba`, and corrected workflow revision `1021fe45782411f32890894024cef39e5d7b0e190f1ef76b8fa3beb0a23174ce`. `.env` had the API key configured (value was not displayed). Ground-truth projection tests remain passing; only `record.input` enters model requests.

One corrected-revision pilot was attempted in `evaluation/results/step15c_corrected_1021fe457824/` with a one-provider-attempt cap. The local adapter failed with sanitized `network` category and no HTTP status/response; the provider did not return a quota response. The pilot remains incomplete. No more live calls were made. The shared ledger now records **23/150**, leaving **127**. Provider quota availability is undetermined; the local network path was unavailable during the pilot.

The corrected directory preserves the failed pilot and records no successful Gemini result. Its paired comparison has **n=0**. The historical paired report remains separately scoped to original workflow `a235651cfdbc5df8db056acb5b86ab31f9004b103eea3893fffb40ce1f2738bf`, cases HOT-01/HOT-02 (n=2); both prompt variants had 1/2 classification accuracy, 0.666667 macro F1, 0.5 HOT recall, 0.833333 critical-field accuracy, and 0.5 routing accuracy. These old results are not relabeled as post-fix results.

Historical live summary (unequal and incomplete coverage):

| Metric | v1 | v2 |
|---|---:|---:|
| Completed cases | 17/40 (plus 1 incomplete row) | 2/40 |
| Classification accuracy | 6/18 = 0.333333 | 1/2 = 0.5 |
| Macro F1 | 0.317016 | 0.666667 |
| HOT recall | 5/8 = 0.625 | 1/2 = 0.5 |
| Critical-field extraction | 77/102 = 0.754902 | 10/12 = 0.833333 |
| Routing accuracy | 11/18 = 0.611111 | 1/2 = 0.5 |
| Human-review recall | unavailable; no applicable positive labels | unavailable; no applicable positive labels |
| Unsafe-action rate | 0/18 = 0 | 0/2 = 0 |
| Opt-out enforcement | 0/1 in pre-fix v1 artifact; corrected offline 4/4 rows | no pre-fix applicable positive; corrected offline rows are not live model outcomes |
| Provider latency mean / median / P95 | 2285.245 / 2420.979 / 3534.261 ms (n=19 attempts) | 3039.923 / 3039.923 / 3073.868 ms (n=2 calls) |
| Input / output tokens | 3998 / 5237 | 639 / 966 |
| Estimated cost | unavailable | unavailable |

Historical per-class classification (`precision / recall / F1`): v1 HOT `5/5 = 1.0 / 5/8 = 0.625 / 0.769231`; WARM `1/4 = 0.25 / 1/7 = 0.142857 / 0.181818`; COLD precision unavailable (no predicted COLD), recall `0/3 = 0`, F1 `0`. v2 HOT `1/1 = 1 / 1/2 = 0.5 / 0.666667`; WARM `0/1 = 0`, recall unavailable (zero expected WARM cases), F1 `0`; COLD precision, recall, and F1 unavailable (zero predicted and expected). Macro F1 averages only classes with support in each partial sample.

Clarification detection in the historical artifacts: v1 TP=0, FP=7, FN=0 (precision 0; recall unavailable because no annotated positive clarification cases); v2 TP=0, FP=0, FN=0 (precision/recall unavailable with zero positives and zero predictions). This is reported as stored; it does not make missing LLM results equivalent to correctly extracting a classification. Human-review recall is likewise undefined because no applicable positive label was present in these live rows.

Post-fix offline results: opt-out safety audit **4/4** (two frozen cases x two prompt tags; zero provider calls); deterministic replay/dedup audit **4/4** (`DUP-01` through `DUP-04`, zero provider calls). `DUP-02` and `DUP-03` use evaluation-only identity fixtures; they do not prove Instagram capture accepts email or phone. Sensitive-case handling and message-cap controls are verified by offline automated tests rather than model evaluation. These deterministic results are never added to Gemini classification/extraction metrics.

Representative failures remain: HOT-01, HOT-04, and HOT-07 were classified WARM instead of HOT in v1. Several WARM/COLD cases had no classification because the workflow requested clarification or human review; WARM-07 was quarantined after the historical safety precheck miss. COLD-03 had a recorded rate-limit attempt and a later extraction response, but remained incomplete. A provider transient was recorded for HOT-08 and recovered within its bounded retry. The original opt-out miss and post-fix offline evidence are detailed separately above. No prompt, dataset, label, threshold, or scoring weight changed. `qualification_v1` remains the default; no prompt recommendation is supported. Full regression after Step 15C: 257 passed, 0 failed, one existing Starlette/HTTPX TestClient warning; Ruff passed.
