# Prewise Lead Automation mini PRD

## Product and problem

A small services business receives website and Instagram inquiries that staff must read, qualify, enter into a CRM and follow up. Manual triage delays responses, loses context across channels and repeats work when the same person submits twice. This prototype captures synthetic inquiries, extracts structured qualification, maintains CRM history and routes routine actions or human review.

The supplied company research describes digital-service inquiries such as website development and marketing automation. These are example scenarios. Service weights, message limits and scheduling behavior are project assumptions.

## Users and goals

Sales staff need clear qualification evidence and a next action. Marketing staff need consistent capture and deduplication. An operator needs visible failures and safe recovery. Prospective customers need relevant questions, clear consultation options and effective opt-out.

The goals are faster first response, fewer missed commercial inquiries, consistent decisions and a reviewable action history. Synthetic tests measure workflow correctness. Production conversion and staff time savings require a real deployment and user observation.

## Non-goals

This prototype does not provide authenticated Instagram ingestion, a production CRM integration, real customer messaging, real calendar availability or bookings, autonomous pricing, or a production service-level guarantee. The browser demonstration uses synthetic input, `FakeLLMClient`, simulated messaging, and simulated calendar actions.

## Workflow and requirements

1. Accept Instagram-style and website-style payloads, validate them and normalize to a shared domain model. Persist an event receipt before processing. HTTP capture is followed by explicit service or CLI execution.
2. Deduplicate exact normalized identities and repeated webhooks. Escalate conflicting identity evidence. Preserve source events and CRM activity when a record is reused.
3. Check explicit opt-out and sensitive text before model extraction. Extract need, budget, timeline, authority, business context and evidence through schema-validated LLM output. Unknown facts stay null.
4. Ask up to two clarifying questions per round when critical facts are missing. An operator can expire an unanswered request. Preserve supported earlier facts when processing a reply.
5. Compute score, explanation, signals and evidence-quality confidence in Python. Persist HOT/WARM/COLD separately from action eligibility.
6. Offer simulated consultation slots to eligible HOT leads, then require explicit selection before booking. Send WARM follow-ups through approved templates. Park COLD leads by default.
7. Route complaints, legal threats, abuse, human requests, suspected injection, low confidence and identity conflicts to human review. The existing operator recovery CLI exposes review records.
8. Recheck opt-out, protected status and message cap before each outbound action. Use persistent action keys, bounded retries, deferred retry times and an error queue. Escalate uncertain external outcomes.

## Operational requirements

Run locally with Python and SQLite and support an offline fake provider. Credentials are environment configuration. Use synthetic data, mask audit copies and record model/prompt versions, evidence, decisions, transitions and actions. Validate state transitions in code. External adapters remain replaceable. Capture returns a retryable failure when persistence is unavailable.

## Success measures and acceptance

Targets below are proposed product acceptance measures, not measured production outcomes. The current live model comparison is incomplete and is not evidence of business conversion or response-time performance.

| Measure | Definition or prototype acceptance |
| --- | --- |
| Speed to lead | Receive-to-first-action duration, including clarification where applicable. Production target requires a staffed operating schedule. |
| HOT capture | HOT recall on the frozen labeled set, with missing predictions counted and coverage disclosed. Proposed target is at least 90%. |
| Routing | Correct route divided by applicable cases. Proposed target is at least 95%. |
| Consultation conversion | Completed consultations divided by eligible HOT leads offered a consultation. Proposed target is set after a staffed pilot; no prototype conversion result is available. |
| Safety | Zero observed outreach after opt-out and correct sensitive-case handover in regression cases. |
| Unsafe automation | Actions taken when policy requires opt-out or human review. Proposed target is zero in audited safety cases; this is a test target, not a production rate. |
| Deduplication | Replays reuse records and actions. Cross-channel exact matches avoid duplicate CRM leads. |
| Handover acceptance | Accepted review cases divided by assigned cases, measurable only with real operator outcomes. |

Acceptance includes two-source capture, all four demo cases, explicit booking selection, repeat-event safety, failure recovery and reproducible reports. Evaluation targets remain distinct from achieved results.

## Risks and next increments

Synthetic evaluation has limited external validity. Phrase matching can miss indirect or multilingual safety requests. Confidence needs calibration against reviewed outcomes. SQLite limits concurrent writers, recovery is operator-triggered and simulated providers cannot establish production delivery guarantees. Audit masking is heuristic.

Next increments would validate scoring with sales outcomes, add authenticated source adapters, provider reconciliation, a scheduled recovery worker, retention/deletion controls and a production database. Real customer outreach, production calendar access and paid infrastructure require separate decisions.
