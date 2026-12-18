# Implemented lead workflow

The diagram shows implemented application behavior. Website and Instagram are request-schema sources; no production social-network integration is present. The Gemini adapter can perform real extraction only when explicitly configured. The browser demonstration always uses `FakeLLMClient`, a local SQLite database, and simulated messaging/calendar actions.

```mermaid
flowchart TD
    W[Website inquiry payload] --> API[FastAPI capture and validation]
    IG[Instagram-style inquiry payload] --> API
    API --> N[Normalize fields and timestamps]
    N --> EV[Persist source webhook event]
    EV --> ID[Resolve normalized identity / detect conflict]
    ID --> CRM[(SQLite CRM and identity records)]
    ID --> ACK[Return event receipt]
    ACK --> TRIGGER[Explicit workflow service or CLI invocation]
    TRIGGER --> REPLAY{Already processed or protected?}
    REPLAY -->|Replay| PRIOR[Return existing outcome; no duplicate action]
    REPLAY -->|New eligible work| SAFETY{Opt-out or sensitive safety check}
    SAFETY -->|Opt-out| OPTOUT[Mark opted out; suppress follow-up and eligible retries]
    SAFETY -->|Sensitive / identity conflict / human request| HUMAN[Persist human-review requirement]
    SAFETY -->|Allowed| LLM[Structured qualification extraction]
    LLM --> VALID{Pydantic schema validation}
    VALID -->|Retryable provider / invalid output| RETRY[Bounded retry or repair]
    RETRY --> LLM
    RETRY -->|Exhausted / deferred| ERR[Error queue and sanitized audit metadata]
    VALID -->|Valid Qualification| QSTORE[Persist qualification and evidence]
    QSTORE --> CRM
    QSTORE --> MISSING{Critical information missing?}
    MISSING -->|Yes and rounds available| CLARIFY[Ask approved clarification questions]
    CLARIFY --> SENDCHECK{Opt-out, status, cap, idempotency checks}
    SENDCHECK -->|Allowed| ACT[Persist action and activity]
    ACT --> CRM
    ACT --> ACTIONTYPE{Prepared action type}
    ACTIONTYPE -->|Clarification| WAIT[Customer reply or operator expiry]
    WAIT --> TRIGGER
    MISSING -->|No / rounds exhausted| SCORE[Deterministic Python scoring and confidence]
    SCORE --> CRM
    SCORE --> ROUTE{Route}
    ROUTE -->|HOT and eligible| PREPINVITE[Prepare consultation invitation]
    PREPINVITE --> SENDCHECK
    SENDCHECK -->|Allowed| ACT[Persist idempotent action and activity]
    ACTIONTYPE -->|HOT invitation| SLOT[Show simulated invitation and offered slots]
    SLOT --> SELECT[Explicit customer slot selection]
    SELECT --> BOOKCHECK{Validate slot, status, and booking key}
    BOOKCHECK -->|Valid and new| BOOK[Simulated calendar booking]
    BOOKCHECK -->|Replay| PRIOR
    BOOK --> CONFIRM[Simulated confirmation]
    CONFIRM --> BOOKACT[Persist booking action and activity]
    BOOKACT --> CRM
    ROUTE -->|WARM| PREPFOLLOW[Prepare approved follow-up]
    PREPFOLLOW --> FOLLOWCHECK{Opt-out, status, cap, idempotency checks}
    FOLLOWCHECK -->|Allowed| FOLLOW[Simulated message action]
    FOLLOW --> CRM
    ROUTE -->|COLD| PARK[Park / nurture; no default outbound action]
    PARK --> CRM
    ROUTE -->|Low confidence / concern| HUMAN
    OPTOUT --> CRM
    HUMAN --> CRM
    CRM --> ACTIVITY[Activity history]
    CRM --> AUDIT[Masked audit records]
    ACT -->|Failure| ERR
    FOLLOW -->|Failure| ERR
    BOOK -->|Database contention| ERR
    ERR --> RECOVER[Operator recovery CLI]
    RECOVER -->|Known safe failure| SENDCHECK
    RECOVER -->|Uncertain outcome| HUMAN
    ERR --> AUDIT
```

## Execution boundaries

- Capture validates and persists an event and attempts identity resolution. Capture does not automatically qualify or send a message.
- A later `LeadAutomationWorkflowService` or CLI invocation runs the workflow. Normalization, identity resolution, state transitions, safety checks, scoring, confidence, routing, message caps, and action idempotency are Python behavior.
- Gemini is a real external provider adapter when intentionally selected. The browser demo does not call Gemini: it uses fixed synthetic `FakeLLMClient` fixtures so the full UI can be demonstrated offline.
- Messaging and calendar actions are simulated. A booking requires explicit selection from offered slots; no external message, calendar event, or meeting is created.
- Events, leads, qualifications, scores, statuses, actions, activity, errors, and audit copies are persisted in SQLite. SQLite's concurrent-writer limitation and the booking contention behavior are described in [known issues](known_issues.md).
- Provider and action retries are bounded. Action keys prevent duplicate local action records; they do not guarantee exactly-once delivery from a real external provider.
- Audit redaction is limited and heuristic. Comprehensive privacy controls remain a separate project limitation.
