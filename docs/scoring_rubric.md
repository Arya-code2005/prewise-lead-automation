# Qualification and scoring rubric v1

This deterministic rubric scores only facts in a validated `Qualification`. Unknown or blank facts receive zero. Scores measure inquiry fit and information clarity; they do not estimate revenue or affordability. The calculation uses no LLM and makes no delivery or booking decisions.

| Factor | Points | Deterministic rule |
| --- | ---: | --- |
| Need / service relevance | 0–3 | 0 missing or explicit out-of-scope; 1 broad relevant inquiry; 2 identifiable need/category; 3 actionable need with an action-oriented service term and specific context. |
| Timeline / urgency | 0–2 | 0 unknown; 1 explicit flexible/future intent or LONG_TERM; 2 immediate/near-term phrase or IMMEDIATE/SHORT_TERM. |
| Budget clarity | 0–2 | 0 unknown, absent, zero or invalid; 1 qualitative budget; 2 explicit positive amount/range. No commercial minimum or affordability threshold is assumed. |
| Decision authority | 0–1 | 1 only when `decision_maker is True`; otherwise 0. |
| Business context | 0–1 | 1 when company or company size is supplied; otherwise 0. Location may improve confidence but earns no points. |
| Consultation intent | 0–1 | 1 only when consultation is explicitly requested. |

### Classification and HOT eligibility

Raw totals classify as **COLD 0–3**, **WARM 4–6**, and **HOT 7–10**. A HOT result additionally requires a 3/3 specific actionable need, a 2/2 near-term timeline, and either a 2/2 explicit budget or confirmed decision authority. A raw score of 7 or more that fails any requirement is conservatively classified WARM; the reason and signals identify the failed eligibility condition. Classification is separate from automation eligibility.

### Confidence and review

Confidence is a deterministic evidence-quality heuristic, not a calibrated probability. It also checks inconsistent timeline/urgency and explicit decision-authority evidence:

`clamp(0.35 + 0.35 × populated-field coverage + 0.30 × evidence coverage − uncertainty penalty − conflict penalty, 0, 1)`

Coverage checks six qualification dimensions (need, budget, timeline, authority, business context, consultation intent); evidence coverage counts known dimensions with a matching field evidence item. Each uncertainty flag deducts 0.10 up to 0.30. Explicit conflict indicators, conflicting source snippets, or detected field inconsistencies deduct 0.20. A result at or below **0.65** is flagged for human review regardless of classification. Missing and unknown values lower coverage; no facts are inferred to fill them.

### Worked examples

- **Hot, 10/10:** actionable website redesign/integration (3), next week (2), positive stated budget (2), confirmed decision-maker (1), company supplied (1), consultation requested (1). Classification HOT if the HOT conditions above are met.
- **Cold, 0/10:** no usable qualification facts. Classification COLD; confidence is low and requires human review.
- **Ambiguous, raw 7/10:** specific need (3), immediate timeline (2), company context (1), consultation request (1), but no explicit budget or decision authority. Classification WARM because HOT eligibility fails.

### Safety and limitations

Opt-out, protected lead statuses, sensitive categories, suspected prompt injection, and identity-conflict events do not proceed through normal scoring. Safety can require human handoff; it does not change factor weights. The action vocabulary and relevance rules are intentionally small deterministic heuristics because no supported-service catalogue is defined. Rubric v1 is not an independent evaluation dataset; Steps 14–15 own model evaluation. `qualification_v1` remains the extraction default; `qualification_v2` is reserved for Step 15 evaluation.
