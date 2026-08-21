# ControlPlane.ai architecture

```text
                         CONTROLPLANE.AI
                              │
            ┌─────────────────┴─────────────────┐
            │                                   │
       PRE-GATE                           POST-GATE
            │                                   │
     Prompt risk check                    AI response
                                                │
              ┌─────────────────────────────────┤
              │                 │                │
              ▼                 ▼                ▼
         PII Detector     Bias Detector    Policy Detector
              │                 │                │
              └─────────────────┼────────────────┘
                                │
                         Grounding Engine (RAG)
                                │
                         Risk Aggregator
                                │
                         Policy Engine
                                │
               ┌────────────────┼────────────────┐
               ▼                ▼                ▼
             ALLOW             EDIT        FLAG / BLOCK
                                │
                    ┌───────────┴───────────┐
                    ▼                       ▼
                AUDIT LOG              FEEDBACK
                                │
                         ANALYTICS ENGINE
```

## Components

| Layer | Implementation |
| --- | --- |
| Frontend | Next.js 15, React, TypeScript, Tailwind, Recharts |
| Backend | FastAPI orchestration, modular detectors |
| Database | SQLite by default (SQLAlchemy). PostgreSQL via `DATABASE_URL` |
| Retrieval | In-process lexical/cosine search over Markdown knowledge base |
| LLM | Provider-agnostic client. `DEMO_MODE=true` uses a deterministic mock |

## Decision path

1. Optional pre-gate on the user prompt (PII request, restricted topics).
2. Generate or accept an AI response.
3. Run privacy, bias, and grounding detectors in parallel.
4. Run the policy-violation detector using those scores.
5. Weighted aggregation with critical-risk override so an average cannot hide a 95+ privacy hit.
6. Application-specific policy → ALLOW / EDIT / FLAG / BLOCK.
7. Persist interaction, component scores, and an audit event.

## What is deterministic vs LLM

- **Deterministic:** PII regex, thresholds, weights, aggregation, decision tree, redaction, audit IDs.
- **Retrieval:** claim extraction + document comparison for grounding.
- **LLM (optional):** response generation when `DEMO_MODE=false` and `LLM_API_KEY` is set. Never treated as the source of quantitative truth.

## Applications and policies (prototype assumptions)

| Application | Profile | Privacy | Hallucination | Bias |
| --- | --- | --- | --- | --- |
| Customer Support | BALANCED | 70 | 75 | 70 |
| Employee Copilot | STRICT | 40 | 55 | 50 |
| Decision Support | VERY STRICT | 30 | 40 | 35 |

Regional variants (India / EU / US) exist to show configurable governance. They are **not** a legal-compliance engine.
