# Interview walkthrough

## Sixty-second introduction

“This project automates inbound lead operations for a services business. Website and Instagram-style payloads enter a shared CRM workflow. A model extracts structured qualification and supporting evidence. Python enforces the scoring rubric, state transitions, safety gates and action rules. Eligible HOT inquiries receive simulated consultation options, and a booking requires explicit customer selection. WARM inquiries get approved follow-ups, while COLD inquiries are parked. Sensitive or uncertain cases go to human review. The project includes duplicate protection, bounded retries, operator recovery and masked audit history. The frozen synthetic dataset supports repeatable prompt comparison. The current live comparison is partial because of provider rate limiting, and its HOT misses are documented. The demo runs offline with disclosed fake extraction and simulated external actions.”

Review this wording and the AI-assistance disclosure before using it as personal narration.

## Thirty-minute flow

| Minutes | Topic and evidence |
| --- | --- |
| 0–3 | Problem, users and scope from the mini PRD. |
| 3–8 | Diagram, capture receipt and explicit workflow trigger, adapter boundaries. |
| 8–13 | Domain schema, identities, event/action keys, state transitions and history. |
| 13–18 | Scoring factors, HOT gates, confidence, opt-out and handover. |
| 18–23 | Paired evaluation, missing predictions, HOT misses, historical safety correction. |
| 23–26 | Failure/recovery demo, SQLite trade-offs, installation and future improvements. |
| 26–30 | Questions and clarification. |

## Project-specific questions

1. **What makes this a workflow with agent behavior?** Extraction influences clarification, scoring and routing across persisted state and multiple interactions. Code constrains decisions and handover. Its orchestration uses a plain Python service layer.

2. **Where does the complete workflow start?** `LeadAutomationWorkflowService.process_event` connects qualification, scoring, routing and actions. FastAPI capture first persists and resolves an event. The CLI or caller explicitly triggers processing.

3. **Why deterministic scoring?** The 10-point rubric produces repeatable explanations, enforces HOT gates and keeps customer text from directly setting commercial actions. Extraction quality still affects the facts supplied to the scorer.

4. **What does the model return?** Strict `Qualification` data, including need, budget, timeline, authority, context, evidence, missing fields and safety flags. Pydantic rejects unexpected fields such as score or route.

5. **How are unknowns handled?** Nullable facts stay null. Explicit negatives, such as no budget or lack of authority, remain distinguishable from unknown values. Clarification can ask up to two targeted questions per round.

6. **How does HOT eligibility work?** A total of at least seven also needs a specific actionable need worth three points, a near-term timeline worth two with evidence, and either explicit budget or confirmed authority. Missing a gate downgrades the class to WARM.

7. **How is confidence calculated?** It combines populated-field coverage and evidence coverage with uncertainty/conflict penalties. Values at or below 0.65 require review. It is an evidence-quality heuristic with no calibrated conversion interpretation.

8. **What happens if the customer does not answer?** An operator invokes clarification expiry. The workflow records the no-response event and enables conservative scoring/review. There is no automatic expiry scheduler.

9. **How are duplicate people resolved?** Normalized exact email/phone and scoped Instagram identities point to a lead. Conflicting identity evidence requires review. Phone normalization does not infer an unknown country code.

10. **How are duplicate webhooks handled?** Supplied source/event identifiers have a database uniqueness constraint. API replay returns HTTP 409. Processing an existing event again reuses the outcome and action keys. Calls without an external ID can create separate event records.

11. **Can raw Instagram payloads match a website email automatically?** They accept Instagram sender fields, without an email/phone capture field. The workflow supports normalized identities, and DUP-02/03 explicitly use evaluation-only identity fixtures. A production channel adapter would need a supported shared identity.

12. **How are status transitions enforced?** `LeadTransitionService` calls the domain transition validator and conditionally updates the current status inside the caller's transaction. Activity records describe transitions. Protected statuses block further normal automation.

13. **When is a meeting booked?** An eligible HOT inquiry first receives simulated offered slots. A separate explicit selection calls booking. Invitation alone leaves the lead SCORED, and successful booking records BOOKED.

14. **Does action idempotency prove exactly-once external delivery?** The unique ledger key prevents duplicate action rows and supports safe simulation retries. Real providers need idempotency/reconciliation because an external side effect can succeed before the local acknowledgement is committed.

15. **How does prompt-injection protection work?** Deterministic screening precedes extraction, system instructions and customer JSON are separate, the output schema is restricted, and code owns action rules. Text screening remains heuristic and cannot establish complete protection.

16. **What changed in Step 13B?** The original STOP matcher missed a stop token at the end of a longer inquiry. The corrected deterministic phrases cover broader English/Hinglish wording and negative examples. Tests cover retry cancellation, booking preservation and replay without reactivation.

17. **What happens after opt-out?** Extraction and new outreach are suppressed. Eligible pending/failed outbound work is cancelled or skipped. A successful prior booking remains recorded, while automated confirmation retries are suppressed.

18. **Which cases need a human?** Complaints, legal threats, abuse, human requests, suspected injection, identity conflicts, low confidence and exhausted/uncertain failures. Review records are visible through the operator CLI. Staffing and automatic owner assignment remain deployment concerns.

19. **How do retries work?** Failures are classified. Bounded attempts use jitter/backoff and retry eligibility times, with Retry-After handling where available. Permanent failures are escalated. Recovery is operator-triggered.

20. **What if SQLite is unavailable?** Capture returns a retryable HTTP 503. An unavailable database cannot persist its own error queue record. The caller must retry with the same external event identifier. A separate durable spool would be a future option.

21. **What does the evaluation compare?** Frozen v1 and v2 prompts on the same model, schema, scoring/routing rules and dataset, with isolated state and interleaved case order. Only input events reach extraction. Expected labels and rationale remain evaluator-side.

22. **What are the current results?** The corrected live run completed 27/80 case–prompt results before HTTP 429. Thirteen cases completed under both prompts. Paired accuracy is 6/13 versus 5/13, and both recalled 5/8 HOT cases. That subset contains no COLD cases. V1 remains default.

23. **Why were three HOT leads missed?** Replaying saved qualifications shows the frozen need vocabulary gives two points to several specific descriptions, failing the three-point HOT need gate. Labels were preserved and the scorer was kept frozen. A separate development set should guide future vocabulary changes.

24. **Why are some WARM predictions missing?** The workflow is awaiting critical clarification while the annotations expect a conservative WARM class. Those missing predictions stay in accuracy denominators. Workflow timing and evaluation timing need alignment in future dataset design.

25. **What do the 80 offline executions establish?** Both prompt tags finish all 40 scenarios through the harness with an empty fake extractor. They establish executable paths. Dedicated fake fixtures demonstrate routes and booking. These are distinct from live extraction quality evidence.

26. **How were cost and latency measured?** Provider call timing and retained token usage are recorded separately from workflow timing. Dated official standard rates estimate the recorded input/candidate-output component. Full thinking-token cost and actual billing remain unavailable.

27. **Why SQLite and replaceable adapters?** SQLite keeps local setup simple and reproducible. Repository and adapter boundaries provide migration points for a production database, source integration and delivery provider without rebuilding domain contracts.

28. **What is required for production scale?** Authenticated webhook adapters, a production database, scheduled recovery, provider reconciliation, staffed review, retention/deletion controls, operational monitoring and validation on real reviewed outcomes. The current implementation makes limited concurrency and security claims.

29. **How can a junior run the project?** The root setup script installs/checks a local Python environment. The start script offers an offline demo, API mode and test mode. The beginner guide covers missing Python, copied environments and network failures.

30. **How were coding assistants used?** The supplied history records ChatGPT planning and Codex assistance with implementation, tests, analysis and documentation, alongside candidate review/local verification. Confirm the personal contribution statement before submission.
