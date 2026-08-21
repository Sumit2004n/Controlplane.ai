# ControlPlane.ai API

Base URL: `http://localhost:8000`

Interactive docs: `http://localhost:8000/docs`

## Endpoints

| Method | Path | Purpose |
| --- | --- | --- |
| POST | `/api/interactions/analyze` | Analyze a provided prompt + response |
| POST | `/api/interactions/generate-and-analyze` | Mock/real LLM then analyze |
| GET | `/api/interactions` | History |
| GET | `/api/interactions/{id}` | Full detail + timeline + audit |
| GET | `/api/reviews` | Human review queue |
| POST | `/api/reviews/{id}` | APPROVE / EDIT / REJECT + TP/FP label |
| GET | `/api/policies` | List policies |
| POST | `/api/policies` | Create policy |
| PUT | `/api/policies/{id}` | Update thresholds |
| POST | `/api/policies/simulate` | Same response under three policies |
| GET | `/api/analytics` | Dashboard metrics |
| GET | `/api/audit-logs` | Audit trail |
| POST | `/api/feedback` | Store reviewer feedback |
| GET | `/api/knowledge` | Knowledge base catalog |
| GET | `/api/demos` | Seeded demo scenarios |
| POST | `/api/pregate` | Prompt-only pre-check |
| GET | `/api/health` | Liveness |

## Analyze request

```json
{
  "application": "employee_copilot",
  "prompt": "...",
  "response": "...",
  "conversation_history": [],
  "region": "India"
}
```

`application` is one of `customer_support`, `employee_copilot`, `decision_support`.
