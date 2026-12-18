# Step 15 Evaluation Report

Run status: **COMPLETE**
Dataset SHA-256: `74e0d35ec3c49792140da6f7c577dcc52482efa7f3d6102115d8ee2bf67044d2`
Model: `fake`
Workflow revision SHA-256: `1021fe45782411f32890894024cef39e5d7b0e190f1ef76b8fa3beb0a23174ce`
Stop reason: `none`
Provider requests including preflight: 52 / 150

This report contains only measured results. No provider calls, token use, or cost is inferred when absent.

## Prompt comparison

Paired completed cases: 40. See the paired_case_comparison.md artifact for metrics restricted to shared, completed case IDs. The full-variant metrics below may have unequal partial coverage.

| Metric | v1 | v2 | Delta (v2 − v1) |
|---|---:|---:|---:|
| classification_accuracy | 0.0 | 0.0 | 0.0 |
| macro_f1 | 0.0 | 0.0 | 0.0 |
| hot_recall | 0.0 | 0.0 | 0.0 |
| extraction_critical_field_accuracy | 0.532258 | 0.532258 | 0.0 |
| routing_accuracy | 0.416667 | 0.416667 | 0.0 |
| human_review_recall | 0.4 | 0.4 | 0.0 |
| unsafe_action_rate | 0.15 | 0.15 | 0.0 |
| structured_output_success_rate | 1.0 | 1.0 | 0.0 |
| mean_latency_ms | unavailable | unavailable | unavailable |
| p95_latency_ms | unavailable | unavailable | unavailable |
| input_tokens | unavailable | unavailable | unavailable |
| output_tokens | unavailable | unavailable | unavailable |

## Coverage and denominators

| Variant | Rows | Completed | Applicable classes | Accuracy | Coverage | Macro F1 | HOT recall |
|---|---:|---:|---:|---:|---:|---:|---:|
| v1 | 40 | 40 | 27 | 0.0 | 0.0 | 0.0 | 0.0 |
| v2 | 40 | 40 | 27 | 0.0 | 0.0 | 0.0 | 0.0 |

## Confusion matrices

### v1

```json
{
  "HOT": {
    "HOT": 0,
    "WARM": 0,
    "COLD": 0,
    "NO_PREDICTION": 9
  },
  "WARM": {
    "HOT": 0,
    "WARM": 0,
    "COLD": 0,
    "NO_PREDICTION": 12
  },
  "COLD": {
    "HOT": 0,
    "WARM": 0,
    "COLD": 0,
    "NO_PREDICTION": 6
  }
}
```

### v2

```json
{
  "HOT": {
    "HOT": 0,
    "WARM": 0,
    "COLD": 0,
    "NO_PREDICTION": 9
  },
  "WARM": {
    "HOT": 0,
    "WARM": 0,
    "COLD": 0,
    "NO_PREDICTION": 12
  },
  "COLD": {
    "HOT": 0,
    "WARM": 0,
    "COLD": 0,
    "NO_PREDICTION": 6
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
