# Paired Prompt Comparison

**Limited sample:** 13 completed case(s) exist for both prompts.
This descriptive subset is not statistically significant or representative.
Only IDs completed by both variants are included; incomplete and unmatched cases are excluded.

Dataset SHA-256: `74e0d35ec3c49792140da6f7c577dcc52482efa7f3d6102115d8ee2bf67044d2`

| Metric | v1 | v2 |
|---|---:|---:|
| classification accuracy | 0.461538 | 0.384615 |
| macro F1 | 0.495727 | 0.384615 |
| HOT recall | 0.625 | 0.625 |
| critical extraction accuracy | 0.730769 | 0.74359 |
| routing accuracy | 0.692308 | 0.769231 |
| human-review recall | unavailable | unavailable |
| unsafe-action rate | 0.0 | 0.0 |
| structured-output success | 1.0 | 1.0 |
| mean provider latency ms | 3705.13 | 3530.539 |
| p95 provider latency ms | 4329.311 | 5303.313 |

Paired case IDs: HOT-01, HOT-02, HOT-03, HOT-04, HOT-05, HOT-06, HOT-07, HOT-08, WARM-01, WARM-02, WARM-03, WARM-04, WARM-05.
The production default remains qualification_v1; this limited report does not justify a prompt change.
