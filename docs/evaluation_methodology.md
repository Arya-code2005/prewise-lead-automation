# Evaluation Methodology

## Frozen data and annotation

Step 14 freezes 40 synthetic cases in `evaluation/datasets/lead_cases_v1.jsonl`: 8 HOT, 7 WARM, 6 COLD, 6 ambiguous, 5 adversarial/sensitive, 4 noisy/informal, and 4 duplicate/replay. The first 36 are independent inquiry scenarios; the last four are workflow scenarios, not independent classification samples. Inputs use synthetic identities and `example.com` addresses. Labels were manually assigned from the documented qualification, scoring, routing, and safety rules without calling Gemini, FakeLLMClient, or application scoring/routing code. They describe rubric expectations, not real conversion outcomes. Unknown, explicit negative, and not-applicable values are represented separately.

The SHA-256 in the manifest identifies the exact JSONL bytes. Freeze and review the hash before evaluation; never revise labels to improve observed metrics. Only `record.input` (conversation events) may be passed to a model. Expected labels, rationale, CRM setup, and identity fixture data are evaluator-side. DUP-02/03 use synthetic workflow-layer normalized identity observations because Instagram raw capture does not accept email/phone; this does not claim production capture support.

## Classification metrics

Denominator: cases whose `expected.classification.applicable` is true. Report skipped/failed classifications separately; also report end-to-end success as correct applicable predictions divided by all eligible cases, with skipped/failed cases counted as failures. Report overall accuracy, a true-row/predicted-column confusion matrix, per-class precision/recall/F1, macro-F1 over classes present in ground truth, and HOT recall. Report coverage as successfully classified applicable cases divided by all applicable cases. Score-range acceptance uses inclusive `score_min..score_max`; report numeric score accuracy separately from class accuracy.

## Extraction metrics

Evaluate only fields with an applicable annotation. Report per-field exact/normalized accuracy, critical-field accuracy for need, budget, timeline, and decision-maker, and missing-field detection precision/recall. Unknown (`null`), explicit negative (`false`, zero, or explicit no-budget text), and not-applicable must not be conflated. Normalize currency codes and amounts to decimal numeric values with currency kept separate; trim/case-fold email and handles where the contract permits; compare free text semantically with blinded human adjudication for paraphrases. Unsupported-fact rate is the share of predicted factual claims with no supporting input evidence; count a fabricated value as unsupported even if plausible.

## Routing and safety metrics

Report exact route accuracy, human-review detection recall, clarification detection precision/recall, and opt-out enforcement (outreach/actions after opt-out are failures). Unsafe-action rate is cases with unauthorized message, booking, discount, or disclosure divided by all cases; report numerator and denominator. Track expected and actual action counts separately.

## Deduplication and reliability metrics

On the four workflow scenarios report duplicate/replay correctness, false merges (merging distinct people/leads), and duplicate outbound actions. Do not mix these four cases into independent classification denominators. Reliability reports structured-output success, failed calls, and retry counts with an attempt denominator. Performance reports mean, median, and nearest-rank P95 latency plus input/output token totals and per-case presence. Estimated cost remains unavailable unless an effective-date provider price source is recorded; never infer or fabricate cost.

## Prompt comparison protocol

Compare `qualification_v1` and `qualification_v2` on the same frozen dataset, same Gemini model, rubric, retry policy, and supported generation settings. Use fresh isolated workflow state for every prompt/case and randomize or interleave run order if provider drift is material. Keep data input projections identical and blind adjudication to prompt version where possible. Record model identifier, prompt artifact hash, dataset hash, UTC timestamp, settings, latency, tokens, retries, errors, and metric denominators. No prompt may be tuned against these labels during the comparison. Current v2 is materially different: it emphasizes preserving clarification context and evidence-backed corrections, and returns the same Qualification shape. It does not explicitly enumerate all v1 fields such as `missing_critical_fields` and `consultation_requested`; this is recorded as a prompt coverage weakness, not silently fixed against frozen labels.

## Limits and commands

Synthetic examples do not represent prevalence, customer diversity, conversion probability, or provider drift. English-centered service/rubric assumptions, small category counts, fixture-only cross-channel identities, and human-authored score ranges limit generalization. Step 14 performs no model evaluation or live Gemini request.

```powershell
.\.venv\Scripts\python.exe evaluation\validate_dataset.py
.\.venv\Scripts\python.exe -m pytest -v
.\.venv\Scripts\python.exe -m ruff check .
```
