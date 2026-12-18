# Step 15 Evaluation Report

Run status: **PARTIAL**
Dataset SHA-256: `74e0d35ec3c49792140da6f7c577dcc52482efa7f3d6102115d8ee2bf67044d2`
Model: `gemini-3.5-flash-lite`
Workflow revision SHA-256: `1021fe45782411f32890894024cef39e5d7b0e190f1ef76b8fa3beb0a23174ce`
Stop reason: `quota_or_rate_limit_after_bounded_retries`
Provider requests including preflight: 52 / 150

This report contains only measured results. No provider calls, token use, or cost is inferred when absent.

## Prompt comparison

Paired completed cases: 13. See the paired_case_comparison.md artifact for metrics restricted to shared, completed case IDs. The full-variant metrics below may have unequal partial coverage.

| Metric | v1 | v2 | Delta (v2 − v1) |
|---|---:|---:|---:|
| classification_accuracy | 0.428571 | 0.357143 | -0.07142799999999999 |
| macro_f1 | 0.484615 | 0.384615 | -0.10000000000000003 |
| hot_recall | 0.625 | 0.625 | 0.0 |
| extraction_critical_field_accuracy | 0.738095 | 0.75 | 0.011905000000000054 |
| routing_accuracy | 0.714286 | 0.714286 | 0.0 |
| human_review_recall | unavailable | unavailable | unavailable |
| unsafe_action_rate | 0.0 | 0.0 | 0.0 |
| structured_output_success_rate | 1.0 | 0.928571 | -0.07142899999999996 |
| mean_latency_ms | 3715.194 | 3296.873 | -418.3209999999999 |
| p95_latency_ms | 4329.311 | 5303.313 | 974.0020000000004 |
| input_tokens | 3342 | 4055 | 713 |
| output_tokens | 4455 | 4514 | 59 |

## Coverage and denominators

| Variant | Rows | Completed | Applicable classes | Accuracy | Coverage | Macro F1 | HOT recall |
|---|---:|---:|---:|---:|---:|---:|---:|
| v1 | 14 | 14 | 14 | 0.428571 | 0.642857 | 0.484615 | 0.625 |
| v2 | 14 | 13 | 14 | 0.357143 | 0.571429 | 0.384615 | 0.625 |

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
    "NO_PREDICTION": 5
  },
  "COLD": {
    "HOT": 0,
    "WARM": 0,
    "COLD": 0,
    "NO_PREDICTION": 0
  }
}
```

### v2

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
    "WARM": 0,
    "COLD": 0,
    "NO_PREDICTION": 6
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

Reproduce with `python -m evaluation.runner --prompt both --provider gemini --model gemini-3.5-flash-lite --resume --request-budget 150`.
