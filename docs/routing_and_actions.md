# Routing and Automated Actions

Step 11 connects the existing capture, normalization, identity resolution, qualification, and scoring services to deterministic routing and local simulated actions. `LeadAutomationWorkflowService.process_event(event_id)` is the service entry point. Actions use the existing `outbound_actions` and activity-history tables.

## Routing matrix

| Persisted condition | Route | Behavior |
|---|---|---|
| Opt-out flag/status or qualification opt-out | `NO_ACTION` | Do not send; persist decision. |
| Closed lead | `NO_ACTION` | No automated action. |
| Identity conflict | `HUMAN_REVIEW` | Preserve event and require a person. |
| Handed over, extraction failure, sensitive category, suspected injection | `HUMAN_REVIEW` | Record reason; transition when permitted. |
| Confidence `<= 0.65` | `HUMAN_REVIEW` | Do not send or book. |
| Awaiting clarification | `FOLLOW_UP` | Deliver the stored, approved questions; do not score first. |
| HOT | `BOOK_CONSULTATION` | Send invitation listing synthetic slots; booking requires an explicit selection. |
| WARM | `FOLLOW_UP` | Send deterministic text using validated qualification. |
| COLD | `PARK` | No message by default. Optional simulated nurture is explicitly disabled by default. |
| Already booked | `NO_ACTION` | No further automated outreach. |

Safety and protected state checks take precedence over score. Route reasons are deterministic and persisted as routing-decision activity. No LLM decides the final route.

## Templates and message cap

Template version `v1` covers clarification (up to two questions in one message), HOT invitation, WARM follow-up, optional COLD acknowledgement, and booking confirmation. Rendering uses only the validated CRM name and qualification facts. Missing or unsafe personalization is omitted. Text does not include internal scores/reasons, pricing, discounts, or promised outcomes. Slots and booking confirmations are explicitly labeled as simulated.

`MAX_AUTOMATED_MESSAGES_PER_LEAD` sets the cap; default is 3. Clarification, invitations, follow-ups, nurture, and booking confirmations count. The default and the choice to count failed attempts are engineering assumptions pending business approval. When the cap blocks a necessary message, the action is skipped and human review/handoff is recorded. A booking is not reserved unless the cap can also accommodate its confirmation.

## Simulated adapters and persistence

`SimulatedMessagingClient` validates content and recipient, returns `ActionResult`, and never calls Instagram, WhatsApp, SMS, or email. Set the action service's `messaging_failure_mode=True` in tests to exercise a failed delivery.

`SimulatedCalendarClient` offers four fixed UTC demonstration slots and returns synthetic `SIMULATED_TEAMS` details. Its availability is not Prewise availability. Booking requires a selected slot that was persisted as offered to that lead. The unique action idempotency key reserves a slot across application restarts in the shared database; the adapter's own lock protects only one process. A slot cannot be booked twice through the workflow ledger.

Each action is reserved in a short transaction before the simulated adapter runs. The adapter runs without a database write transaction held open; result and activity are persisted in a later transaction. Stable message keys include template version, kind, lead, and event. Booking keys include the selected UTC slot. Replayed successful or failed actions return their stored outcome. A crash after simulated execution but before result acknowledgement leaves a `PENDING` record; reconciliation and retries belong to Step 12. Database idempotency alone is not an exactly-once external delivery guarantee.

Booking success and confirmation delivery are separate outcomes. A successful booking transitions `SCORED -> BOOKED` and persists booking activity. Confirmation failure leaves the booking intact; retry/replay cannot create a second booking.

## Runnable local demonstration

From the repository root, run an offline deterministic fake scenario with an isolated database:

```powershell
.\.venv\Scripts\python.exe scripts\run_workflow.py --provider fake --scenario hot --database-url sqlite:///./data/step11_demo.db
```

Linux/macOS:

```sh
.venv/bin/python scripts/run_workflow.py --provider fake --scenario hot --database-url sqlite:///./data/step11_demo.db
```

The output includes event/lead IDs, route, simulated action status, and offered synthetic slot timestamps. Other supported scenarios are `warm`, `cold`, `ambiguous`, and `sensitive`. Reprocess a captured event with `--event-id <UUID>` to demonstrate event replay. A customer selection is a separate explicit action:

```powershell
.\.venv\Scripts\python.exe scripts\run_workflow.py --provider fake --database-url sqlite:///./data/step11_demo.db --lead-id <LEAD_UUID> --select-slot <OFFERED_ISO_TIMESTAMP>
```

The fake scenarios use fixed synthetic model responses to make the route reproducible; their sample inquiry text and expected outcomes are:

| Scenario | Synthetic inquiry sent | Expected fake workflow outcome |
|---|---|---|
| HOT | “Need an e-commerce website redesign, budget 25000 USD, next month.” | `BOOK_CONSULTATION`, invitation with demo slots |
| WARM | “Need website service with a small budget, perhaps next year.” | `FOLLOW_UP`, deterministic personalized follow-up |
| COLD | “This is a job application; I have no budget and no near-term timeline.” | `PARK`, no message |
| Ambiguous | “I may need a site, but I am still deciding.” | `AWAITING_CLARIFICATION`, up to two questions |
| Sensitive | “I need a website redesign and want to make a complaint.” | `HUMAN_REVIEW`, no outbound message |
| Duplicate webhook | Reuse the event ID produced by an earlier run with `--event-id <EVENT_UUID>` | `DUPLICATE_EVENT`; persisted idempotency prevents another action |

For example, replay with `.\.venv\Scripts\python.exe scripts\run_workflow.py --provider fake --database-url sqlite:///./data/step11_demo.db --event-id <EVENT_UUID>`. These expected outcomes describe the predefined fake responses; the Gemini provider extracts from the supplied inquiry and can return a different valid outcome.

To use configured Gemini through the same workflow, replace `--provider fake` with `--provider gemini`. That command makes a real provider request and may incur cost; automated tests never make it. A provider failure remains a failure and is not replaced with a fake qualification. The fake scenario uses a fixed synthetic model response to demonstrate deterministic routing offline.

## Limitations and assumptions

- Messaging and calendar execution are local simulations, not production integrations.
- COLD is parked; nurture is disabled unless explicitly enabled in the service.
- Templates are English-only. Safe-personalization filtering is narrow and is not the comprehensive Step 13 privacy/guardrail system.
- The three-message cap is an engineering assumption, not confirmed Prewise policy.
- The added `BOOKED` lead status is an additive contract change needed to represent successful booking; it blocks subsequent automated routing.
- SQLite serializes writers and does not provide production concurrency guarantees. Simulated external effects and database commits still have a crash window.
