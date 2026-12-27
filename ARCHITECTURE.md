# Architecture

```mermaid
flowchart TD
    A[Complaint: text box or CSV] --> B[app.py: Streamlit UI]
    B --> C[ai.py: smart_handle]
    C --> D[agent.py: keyword rules]
    D --> E{Issue found?}
    E -- No, and API key set --> F[AI picks a label only]
    E -- Yes, or no API key --> G{Risky or unclear?}
    F --> G
    G -- Yes --> H[Hand over to a person]
    G -- No --> I{Order ID present?}
    I -- Yes --> J[Template reply]
    I -- No --> K[Ask for order ID]
```

## Files
- `app.py`: screen, CSV triage, priority sorting, chart and download
- `agent.py`: keyword rules, order ID detection, reply templates
- `ai.py`: optional AI label for unclear messages
- `test_agent.py`: tests

## Design choices
- Risky rules are checked first.
- AI never writes replies or promises.
- If the AI call fails, the case stays with a person.

## Limits
- Keywords can miss spelling variants and mixed issues.
- No live order tracking.
- Repeat complaints are not detected.
