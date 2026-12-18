# Implemented workflow

```mermaid
flowchart TD
    I[Instagram-style payload] --> API[FastAPI capture endpoints]
    W[Website-style payload] --> API
    API --> V[Validate and normalize]
    V --> E[Persist webhook and resolve identity]
    E --> ACK[Return receipt and lead ID]
    ACK --> TRIGGER[Explicit CLI or service invocation]
    TRIGGER --> REPLAY{Already processed or protected?}
    REPLAY -->|Yes| STOP[Return prior outcome without new outreach]
    REPLAY -->|No| SAFETY{Opt-out or sensitive input?}
    SAFETY -->|Opt-out| OUT[Persist OPTED_OUT and suppress pending outreach]
    SAFETY -->|Complaint, legal, abuse, human request, injection| HUMAN[Human review and operator-visible error record]
    SAFETY -->|Clear| LLM[LLM extracts Qualification]
    LLM --> VALID{Schema valid?}
    VALID -->|Retryable failure| RETRY[Bounded retry and repair]
    RETRY --> LLM
    RETRY -->|Exhausted or deferred| ERROR[Error queue or retryable capture response]
    VALID -->|Valid| Q[Persist qualification and evidence]
    Q --> MISSING{Critical information missing?}
    MISSING -->|Rounds available| CLARIFY[Send up to two clarification questions]
    CLARIFY --> REPLY[Reply event or operator-triggered no-response expiry]
    REPLY --> TRIGGER
    MISSING -->|Complete or exhausted| SCORE[Python rubric and confidence]
    SCORE --> ROUTE{Code selects route}
    ROUTE -->|Low confidence or safety concern| HUMAN
    ROUTE -->|HOT| INVITE[Simulated slot invitation]
    INVITE --> SELECT[Explicit customer slot selection]
    SELECT --> BOOK[Simulated booking and confirmation]
    ROUTE -->|WARM| FOLLOW[Personalized approved follow-up]
    ROUTE -->|COLD| PARK[Park with no outbound message by default]
    CLARIFY --> SEND{Opt-out, status, cap and action-key checks}
    INVITE --> SEND
    FOLLOW --> SEND
    BOOK --> SEND
    SEND --> LEDGER[Persist action result and activity]
    LEDGER -->|Delivery failure| ERROR
    ERROR --> RECOVER[Operator recovery CLI]
    RECOVER -->|Safe known failure| SEND
    RECOVER -->|Uncertain outcome| HUMAN
    E -.-> CRM[(SQLite CRM, identities and event history)]
    Q -.-> CRM
    SCORE -.-> CRM
    LEDGER -.-> CRM
    OUT -.-> CRM
    HUMAN -.-> CRM
    CRM -.-> AUDIT[Masked audit with model, prompt, evidence and decision metadata]
```

Capture endpoints persist and resolve the incoming event. An operator then runs `python -m scripts.run_workflow --event-id <event-id> --provider fake` against the same database, or calls `LeadAutomationWorkflowService.process_event`. Capture HTTP responses alone do not establish qualification or delivery.

Messaging and calendar adapters simulate all external actions. A HOT invitation offers demo slots. Booking requires a subsequent explicit selection. Recovery and clarification expiry are operator-triggered. A failed database cannot store its own error record, so capture returns HTTP 503 for caller retry.
