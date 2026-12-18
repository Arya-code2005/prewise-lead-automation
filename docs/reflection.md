# Reflection draft for candidate review

The implementation combines schema-validated AI extraction with deterministic scoring, routing and state transitions. This makes messy inquiries usable while retaining a clear explanation for each commercial action. SQLite keeps the local workflow reproducible, and fake model responses plus simulated actions make failure paths testable without live dependencies.

The evaluation exposed a consequential opt-out defect. The initial matcher missed STOP at the end of a longer inquiry. Evaluator quarantine prevented extraction, but that protection did not establish production enforcement. The correction broadened deterministic wording and added independent positive and negative regression examples, including retry cancellation and booking preservation. Historical failure evidence remains available alongside the corrected offline checks.

The main limitations are synthetic data, heuristic safety detection and confidence, exact-match extraction metrics, operator-triggered recovery and simulated delivery. Live latency and token usage are measured where provider metadata exists. Verified standard rates estimate retained-token cost components, while full billable cost remains unknown. The evaluation report records coverage and provider failures without replacing absent model responses.

With more time, the next work would involve reviewed sales outcomes, confidence calibration, broader multilingual safety examples, production identity capture, delivery reconciliation and retention controls.

**Candidate confirmation required.** Confirm which design decisions you personally reviewed, what you learned and which changes you would prioritize before using this as a personal reflection. The available history records ChatGPT planning and Codex-assisted implementation, documentation and testing, alongside candidate review and local verification. Adjust that disclosure to your actual contribution.
