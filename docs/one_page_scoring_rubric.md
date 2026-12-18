# Lead scoring rubric v1

These configurable engineering assumptions support a services inquiry workflow. They have not been approved as Prewise sales policy. Unknown facts earn zero. Budget points measure clarity, with no assumed price or affordability threshold.

| Signal | Points | Interpretation |
| --- | ---: | --- |
| Need and relevance | 0–3 | Missing/out-of-scope 0, broad interest 1, identifiable need 2, actionable specific service need 3. |
| Timeline | 0–2 | Unknown 0, flexible/future 1, near-term/immediate 2. |
| Budget clarity | 0–2 | Unknown/zero 0, qualitative 1, positive amount/range 2. |
| Authority | 0–1 | Confirmed decision-maker earns 1. |
| Business context | 0–1 | Company or company size earns 1. |
| Consultation intent | 0–1 | Explicit consultation request earns 1. |

**HOT** has 7–10 points, an actionable need worth 3, a near-term timeline worth 2 with supporting timeline evidence, and either an explicit budget worth 2 or confirmed authority. A high raw total missing a HOT gate becomes WARM. **WARM** has 4–6 points or a high total that misses a HOT gate. **COLD** has 0–3 points. Classification and action eligibility are persisted separately.

Confidence is `clamp(0.35 + 0.35 * populated coverage + 0.30 * evidence coverage - penalties, 0, 1)`. Coverage spans need, budget, timeline, authority, business context and consultation intent. Uncertainty deducts 0.10 per flag, capped at 0.30. Detected contradictions deduct 0.20. Confidence at or below 0.65 requires human review. This is an evidence-quality heuristic, not a calibrated probability.

HOT routes to a simulated consultation invitation and explicit slot selection. WARM receives an approved follow-up. COLD is parked by default. Opt-outs suppress outreach. Sensitive inquiries, injection, identity conflicts and protected statuses use safety handling before normal action routing. All outbound actions recheck opt-out, status, the default three-message cap and action idempotency.

Ask up to two targeted questions in a clarification round, with two rounds allowed by default. An operator can expire an unanswered clarification, enabling conservative scoring and review. Missing budget alone does not force a commercial inquiry to COLD, which protects HOT capture while making uncertainty visible. See [the full rubric](scoring_rubric.md) for examples and [measured results](evaluation_report.md) for observed HOT misses.
