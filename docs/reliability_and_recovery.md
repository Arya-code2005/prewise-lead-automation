# Reliability and Recovery

Step 12 adds bounded recovery around the existing provider, workflow, error queue, and simulated action ledger. It does not add a worker, scheduler, or production messaging/calendar adapter.

## Failure classification and retry policy

`app/services/retry_policy.py` classifies known timeout, network, HTTP 429, selected provider errors, and SQLAlchemy `OperationalError` as transient. Authentication/permission, unsupported model, invalid request, other database errors, protected statuses, and unknown exceptions are terminal or require review. Malformed/empty model output uses the existing bounded schema repair path. Unknown exceptions are not retried indiscriminately.

Defaults are at most three attempts including the original, one second initial delay, and 30 seconds maximum backoff. Full jitter and sleep/random sources are injectable. `RETRY_MAX_ATTEMPTS`, `RETRY_INITIAL_DELAY_SECONDS`, and `RETRY_MAX_DELAY_SECONDS` configure these values; attempts are capped at three. Valid `Retry-After` values are honored up to the inline delay maximum. Longer delays are persisted as retry eligibility and require explicit recovery. LLM retries live in the extraction service; the adapter does not retry, avoiding nested retry amplification.

## Error queue and CRM persistence

The existing `error_queue` stores references to lead/event/action, operation, sanitized category/description, attempt budget, eligibility, status, and minimal recovery metadata. Open failures for the same referenced operation are updated rather than duplicated. Repository operations flush; the caller owns commit/rollback. Qualification claim, provider call, and result application are separated so database write transactions do not span provider calls or retry sleeps. A database outage returns an explicit failure and sanitized operational log; it does not claim that an error was recorded while the database is unavailable.

## Outbound action and booking recovery

Retries retain the original action UUID and idempotency key. Before retry, the service rechecks lead status, opt-out, action outcome, budget, message cap, event/booking eligibility, and current slot availability. Successes are not re-executed. Failed attempts count toward the existing message cap. Unknown `PENDING` outcomes are escalated for human review instead of blindly repeating a side effect. A failed booking can be retried only after revalidation. Booking confirmation is a separate action: confirmation recovery preserves `BOOKED` and cannot create another booking. Opt-out remains permitted after booking and stops subsequent communication.

## Interrupted qualification recovery

`processing_started_at` identifies stale in-progress events. Recovery is explicit and checks a configurable age threshold, event state, lead state, and opt-out before continuing. Deferred provider retries carry an eligibility timestamp and bounded count. Recovery preserves previously validated qualification and avoids repeating completed activity where the persisted event state permits.

## Manual recovery CLI

All examples use synthetic data and a local SQLite file. Run from the project root with the configured virtual environment:

```powershell
New-Item -ItemType Directory -Force data | Out-Null
$db = "sqlite:///./data/recovery_demo.db"
.\.venv\Scripts\python.exe scripts\recover.py --database-url $db demo-failure
.\.venv\Scripts\python.exe scripts\recover.py --database-url $db list
.\.venv\Scripts\python.exe scripts\recover.py --database-url $db inspect <error-id>
.\.venv\Scripts\python.exe scripts\recover.py --database-url $db retry <error-id>
.\.venv\Scripts\python.exe scripts\recover.py --database-url $db retry <error-id>
.\.venv\Scripts\python.exe scripts\recover.py --database-url $db batch --limit 10 --dry-run
.\.venv\Scripts\python.exe scripts\recover.py --database-url $db batch --limit 10
.\.venv\Scripts\python.exe scripts\recover.py --database-url $db demo-failure --retry-exhaustion
```

`demo-failure` prints synthetic action/error IDs. `list` includes retry and human-review items; `inspect` shows an individual record, including exhausted failures. The first `retry` can recover an eligible simulated failure; repeating it cannot execute a resolved action again. The batch is bounded to 100 and can be previewed. The exhaustion demo uses zero-delay policy solely to keep the synthetic demonstration quick. Other commands use configured backoff. For interrupted work, use `recover-stale-qualification <event-id>` or the relevant due error via `retry`; `scan-pending` escalates old ambiguous actions. Linux uses `.venv/bin/python` in place of the PowerShell interpreter path.

## Failure recovery matrix

| Failure | Handling | Expected outcome |
|---|---|---|
| Timeout, network, 429, selected 5xx | Bounded extraction retry | Valid result or sanitized recoverable failure |
| Authentication, unsupported model, invalid request | No retry | Explicit failure and review/error metadata |
| Invalid model JSON/schema | Existing bounded repair | Qualification only after local Pydantic validation |
| Long `Retry-After` | Persist eligible time | Explicit later recovery; no long blocking request |
| Database unavailable | Roll back; sanitized log | Explicit failure; no false error-queue success claim |
| Simulated outbound action fails | Persist same action and bounded retry | Retry after current safety checks; exhaustion/review |
| Action remains `PENDING` after interruption | Inspect and escalate | No blind repeat of uncertain side effect |
| Booking confirmation fails | Retry confirmation separately | Booking and `BOOKED` state retained; no second booking |
| Qualification claim becomes stale | Explicit stale-event recovery | Recheck state/opt-out and resume only when safe |

## Limitations and assumptions

- Messaging and calendar adapters are simulations; retry behavior does not establish production delivery guarantees.
- A process crash after a side effect but before database acknowledgement can leave an unknown result. Without persisted adapter reconciliation, the action requires human review; exactly-once external delivery is not claimed.
- SQLite serializes writers and can return lock contention; no production concurrency guarantee is claimed. The conditional action claim is best-effort within SQLite's limits.
- No permanent scheduler or worker processes due retries; an operator runs the CLI.
- Error-record sanitization is limited. Comprehensive privacy controls are Step 13.
- Default three-attempt policy and three-message cap are engineering defaults pending business confirmation. Failed sends count against the cap.
- Stale qualification age defaults to 900 seconds and can be overridden per CLI invocation.

## Verification

Automated tests use temporary databases, fake LLM providers, deterministic retry policy, and simulated adapters. No live Gemini request, customer message, or real booking is performed by the recovery tests.
