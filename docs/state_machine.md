# Lead Status State Machine

## States and allowed transitions

| Current | Allowed targets |
|---|---|
| NEW | QUALIFYING, HANDED_OVER, OPTED_OUT |
| QUALIFYING | AWAITING_CLARIFICATION, SCORED, HANDED_OVER, OPTED_OUT |
| AWAITING_CLARIFICATION | QUALIFYING, SCORED, HANDED_OVER, OPTED_OUT |
| SCORED | FOLLOW_UP_SENT, BOOKED, HANDED_OVER, CLOSED, OPTED_OUT |
| FOLLOW_UP_SENT | QUALIFYING, HANDED_OVER, CLOSED, OPTED_OUT |
| BOOKED | HANDED_OVER, CLOSED, OPTED_OUT |
| HANDED_OVER | CLOSED, OPTED_OUT |
| CLOSED | OPTED_OUT |
| OPTED_OUT | none |

```mermaid
stateDiagram-v2
  [*] --> NEW
  NEW --> QUALIFYING
  NEW --> HANDED_OVER
  NEW --> OPTED_OUT
  QUALIFYING --> AWAITING_CLARIFICATION
  QUALIFYING --> SCORED
  QUALIFYING --> HANDED_OVER
  QUALIFYING --> OPTED_OUT
  AWAITING_CLARIFICATION --> QUALIFYING
  AWAITING_CLARIFICATION --> SCORED
  AWAITING_CLARIFICATION --> HANDED_OVER
  AWAITING_CLARIFICATION --> OPTED_OUT
  SCORED --> FOLLOW_UP_SENT
  SCORED --> BOOKED
  SCORED --> HANDED_OVER
  SCORED --> CLOSED
  SCORED --> OPTED_OUT
  FOLLOW_UP_SENT --> QUALIFYING
  FOLLOW_UP_SENT --> HANDED_OVER
  FOLLOW_UP_SENT --> CLOSED
  FOLLOW_UP_SENT --> OPTED_OUT
  BOOKED --> HANDED_OVER
  BOOKED --> CLOSED
  BOOKED --> OPTED_OUT
  HANDED_OVER --> CLOSED
  HANDED_OVER --> OPTED_OUT
  CLOSED --> OPTED_OUT
```

`app/domain/state_machine.py` provides deterministic lookup, validation, terminal detection and automation eligibility. Duplicate same-state requests return false without adding activity. Opt-out is terminal and blocks automation; handed-over and closed leads are not eligible for normal automation. `LeadTransitionService` performs a conditional status update against the previously read status, then writes activity in the caller-owned transaction. On a stale write it raises `StaleTransitionError`; on activity or later transaction failure both changes roll back. It does not send messages or invoke an LLM.

The transition map follows the approved proposal with an additive Step 11 `BOOKED` state. A successful customer-selected simulated booking transitions `SCORED -> BOOKED`; booked leads are excluded from normal automation and may later be handed over, closed, or opted out. “Closed” means no reactivation, while explicit opt-out from CLOSED remains allowed so a subsequent opt-out request is retained. SQLite write serialization is a platform constraint; the conditional update also protects against stale state observations.
