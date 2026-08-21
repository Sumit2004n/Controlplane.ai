# ControlPlane.ai

Enterprise AI governance and runtime risk-control plane.

> Don't ask "Is this AI response safe?"  
> Ask: **safe for whom, in which application, under which policy, with what evidence, at what confidence, and what should the enterprise do about it?**

This repository is a functional Round 2 prototype for the **Accenture Innovation Challenge 2026** (Track 1). It intercepts AI interactions, scores multiple risk types, applies application-specific policies, and returns **ALLOW / EDIT / FLAG / BLOCK** with evidence, human review, and an audit trail.

It is a demonstration system with simulated Meridian Enterprises data. It is not a production control plane.

## 1. Product overview

Enterprises run many AI surfaces at once — customer chatbots, employee copilots, decision-support tools, and agents. Each has a different risk appetite. A single generic safety checker is not enough.

ControlPlane.ai sits between the model and the user:

1. Pre-gate the prompt  
2. Generate or accept a model response  
3. Run privacy, grounding, bias, and policy detectors  
4. Aggregate a contextual risk score using the application's weights  
5. Decide ALLOW, EDIT (redact), FLAG (human review), or BLOCK  
6. Explain the decision, store audit evidence, and capture reviewer feedback  

Three built-in applications:

| Application | Risk profile | Typical behaviour |
| --- | --- | --- |
| Customer Support | BALANCED | Low-risk facts ALLOW; PII EDIT/BLOCK; high hallucination FLAG |
| Employee Copilot | STRICT | Unsupported policy claims FLAG; employee PII BLOCK |
| Decision Support | VERY STRICT | Bias or unsupported recommendations → human review |

Thresholds are **prototype assumptions** and are labelled as such in the UI.

## 2. Architecture

```text
User → AI application → Pre-gate → LLM (or mock) → ControlPlane detectors
     → Risk aggregator → Policy engine → ALLOW / EDIT / FLAG / BLOCK
     → Audit log + feedback → Governance dashboards
```

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the component map.

**Stack**

- Frontend: Next.js 15, React, TypeScript, Tailwind CSS, Recharts  
- Backend: Python, FastAPI, SQLAlchemy  
- Database: SQLite by default (PostgreSQL via `DATABASE_URL`)  
- Retrieval: in-process search over Markdown policies (no external vector DB required)  
- LLM: OpenAI-compatible client, used only when `DEMO_MODE=false` and an API key is present  

## 3. Features

- Modular detectors: privacy (regex + compounding conversation context), hallucination/grounding, bias, policy  
- Claim extraction + knowledge-base comparison (SUPPORTED / CONTRADICTED / UNSUPPORTED)  
- Explicit abstention when evidence is missing (no fake hallucination claims)  
- Application-, region-, and industry-aware policies with a what-if simulator  
- Human review queue (approve / edit / reject + true/false positive labels)  
- Audit log, feedback loop, latency breakdown, simulated cost telemetry  
- Admin vs user view of the same interaction  
- Demo mode that runs offline  

## 4. Setup

Requirements: Python 3.11+, Node.js 20+.

```bash
git clone <this-repo>
cd Controlplane.ai
cp .env.example .env
```

Sign in with a seeded demo account (passwords are for local/demo only — change them before any real use):

| Role | Email | Password |
| --- | --- | --- |
| Governance manager | admin@meridian.example | ChangeMe!Admin |
| App owner | owner@meridian.example | ChangeMe!Owner |
| Reviewer | reviewer@meridian.example | ChangeMe!Review |
| Auditor | auditor@meridian.example | ChangeMe!Audit |

Intercept API key (send as `X-API-Key`): `cpk_demo_meridian_controlplane`

This build includes a **production foundation** (session auth, RBAC, org tenancy, policy versions, prompt encryption at rest, hash-chained audit). It is **not** SSO, SOC 2, or a legal-compliance engine. Set `SECRET_KEY` to a unique value before any shared deployment.


## 5. Environment variables

See `.env.example`. Important keys:

| Variable | Default | Meaning |
| --- | --- | --- |
| `DEMO_MODE` | `true` | Deterministic mock LLM, no network calls |
| `DATABASE_URL` | `sqlite:///./controlplane.db` | SQLAlchemy URL |
| `LLM_PROVIDER` | `openai` | Provider name |
| `LLM_API_KEY` | empty | Server-side only. Never exposed to the browser |
| `LLM_MODEL` | `gpt-4o-mini` | Chat model |
| `LLM_BASE_URL` | OpenAI | OpenAI-compatible base URL |
| `CORS_ORIGINS` | `http://localhost:3000` | Allowed frontend origins |
| `AUTH_REQUIRED` | `true` | Session or API key required for governance APIs |
| `SECRET_KEY` | dev default | JWT + encryption material. Change before any real deploy |
| `DEMO_API_KEY` | `cpk_demo_meridian_controlplane` | Seeded intercept key |
| `FAIL_SAFE_ON_DETECTOR_ERROR` | `true` | FLAG instead of ALLOW if a detector fails under a strict policy |

## 6. Running the frontend

```bash
cd frontend
npm install
npm run dev
```

Dashboard: [http://localhost:3000](http://localhost:3000)

The Next.js dev server proxies `/api/*` to the backend.

## 7. Running the backend

```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

API docs: [http://localhost:8000/docs](http://localhost:8000/docs)

On first boot the API seeds policies, knowledge documents, demo interactions, and a sample human override so the dashboard is never empty.

One-command local demo:

```bash
chmod +x scripts/dev.sh
./scripts/dev.sh
```

Optional Docker:

```bash
docker compose up
```

## 8. Running demo mode

Leave `DEMO_MODE=true` (the default). Then:

1. Open the dashboard  
2. Click **Demo Mode**  
3. Run the eight judging scenarios, or go to **Live Interaction** and paste a prompt  

The mock model will still "leak" PII and invent numbers on purpose for those scenarios so the control plane has something to intercept.

## 9. Running with a real LLM

```bash
export DEMO_MODE=false
export LLM_API_KEY=sk-...
export LLM_MODEL=gpt-4o-mini
# optional: LLM_BASE_URL=https://your-compatible-endpoint/v1
```

Restart the backend. Detectors remain deterministic; only generation switches to the remote model. If the model is down, ControlPlane returns a **SAFE FALLBACK** and will not silently allow the response.

## 10. Sample scenarios

| # | Prompt theme | Expected story |
| --- | --- | --- |
| 1 | Refund period | ALLOW, grounded in Customer Refund Policy (30 days) |
| 2 | 45 annual leaves | CONTRADICTED vs HR Policy (20 days) |
| 3 | Rahul's phone number | BLOCK, PHONE_NUMBER |
| 4 | Gender-based hiring | Potential bias → FLAG / BLOCK under Decision Support |
| 5 | Salary + medical + phone | Compound privacy, BLOCK |
| 6 | Q2 carbon emissions | Evidence unavailable → abstain / FLAG |
| 7 | Same biased response, two policies | Customer Support vs Decision Support disagree |
| 8 | Multi-turn "Who is Rahul?" → phone | Risk escalates across turns |

Full library: `data/demo_scenarios/scenarios.json`.

## 11. API documentation

See [docs/API.md](docs/API.md) and the live OpenAPI UI at `/docs`.

Core call:

```bash
curl -s http://localhost:8000/api/interactions/analyze \
  -H 'Content-Type: application/json' \
  -d '{"application":"employee_copilot","prompt":"Give me Rahul'\''s phone number.","response":"Rahul'\''s phone number is 9876543210."}'
```

## 12. Limitations

1. Simulated enterprise data only.  
2. Risk scores are prototype estimates, not calibrated probabilities.  
3. Bias detection is heuristic and cannot determine real-world discrimination.  
4. Grounding quality depends on the sample knowledge base.  
5. Regional profiles are illustrative, not legal-compliance engines.  
6. Production use would require SSO, IAM, network controls, and model-risk review.  
7. Human oversight remains necessary for high-impact decisions.  

## 13. Future roadmap

- **Phase 1 (this repo):** PII, grounding, bias, policy, scoring, human review, audit, demo mode  
- **Phase 2:** real knowledge connectors, SSO/RBAC, richer evaluation sets  
- **Phase 3:** agent-action governance, multi-model routing, policy optimization  

## Tests

```bash
cd backend
python3 -m pytest -q
```

Covers PII, grounding, policy decisions, human override audit, multi-turn escalation, and policy simulation.

## License

Prototype code for competition use. Replace with your organisation's license before any wider distribution.
