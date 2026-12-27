# Architecture
```mermaid
flowchart LR
  T[TMS API] <--> C[tms.py: retry, rate limit, idempotency]
  U[Customer chat /] --> A[app.py]
  H[Eval hooks] --> A
  O[Ops console /ops] --> A
  A --> G[agent.py: rules, confirm, write-back]
  G --> C
```
Writes happen only after the customer confirms. A failed write goes to a person.
