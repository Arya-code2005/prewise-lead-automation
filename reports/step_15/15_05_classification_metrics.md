# 15.5 Classification Metrics

- **Status:** Calculated for observed partial samples.
- **Implementation:** Added accuracy, confusion matrices with missing predictions, per-class precision/recall/F1, macro-F1, HOT recall and coverage with explicit denominators.
- **Files changed:** `evaluation/metrics.py`; `evaluation/results/*_metrics.json`.
- **Verification:** v1: 18 applicable, 9 predictions, accuracy 6/18 (0.333), macro-F1 0.317, HOT recall 5/8 (0.625). v2: 2 applicable, 2 predictions, accuracy 1/2 (0.5), macro-F1 0.667, HOT recall 1/2 (0.5). Samples differ.
- **Bugs/risks:** Partial, unequal samples prohibit a valid prompt recommendation; figures are not statistically significant.
- **Blockers:** Provider quota/rate limit.
- **Next action:** Recompute on the full same set after resuming; keep v1 default until complete comparison and review.
