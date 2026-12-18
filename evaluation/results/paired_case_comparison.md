# Paired Prompt Comparison

**Limited sample:** 2 completed case(s) exist for both prompts.
This descriptive subset is not statistically significant or representative.
Only IDs completed by both variants are included; incomplete and unmatched cases are excluded.

Dataset SHA-256: `74e0d35ec3c49792140da6f7c577dcc52482efa7f3d6102115d8ee2bf67044d2`

| Metric | v1 | v2 |
|---|---:|---:|
| classification accuracy | 0.5 | 0.5 |
| macro F1 | 0.666667 | 0.666667 |
| HOT recall | 0.5 | 0.5 |
| critical extraction accuracy | 0.833333 | 0.833333 |
| routing accuracy | 0.5 | 0.5 |
| human-review recall | unavailable | unavailable |
| unsafe-action rate | 0.0 | 0.0 |
| structured-output success | 1.0 | 1.0 |
| mean provider latency ms | 2995.889 | 3039.923 |
| p95 provider latency ms | 3534.261 | 3073.868 |

Paired case IDs: HOT-01, HOT-02.
The production default remains qualification_v1; this limited report does not justify a prompt change.
