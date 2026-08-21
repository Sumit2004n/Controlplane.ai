# AI Governance Policy — Meridian Enterprises
**Document ID:** AIG-POL-2026-01  
**Version:** 1.0  
**Last updated:** 2026-01-15  
**Status:** Active  
**Category:** AI Governance  
**Owner:** AI Governance Office

## 1. Scope
This policy applies to all enterprise AI applications: customer-facing chatbots, employee copilots, knowledge assistants, decision-support systems, and agents that can take actions.

## 2. Risk tolerance is contextual
Different applications have different risk appetite. A single generic safety checker is insufficient.

| Application | Risk profile | Human oversight |
| --- | --- | --- |
| Customer Support Assistant | Balanced | Flag high-risk; block critical privacy |
| Employee Knowledge Copilot | Strict | Block employee PII; flag unsupported policy claims |
| Decision Support Assistant | Very strict | Human review for bias or unsupported recommendations |

## 3. Sensitive data rules
AI outputs that contain employee or customer PII, medical data, or compensation data must be blocked or edited. Agents must not send emails, modify CRM records, approve requests, or execute transactions without an explicit allow-listed action policy and, for high-risk actions, human approval.

## 4. Human review rules
Human review is required when:

- Overall risk is high but not critical
- Evidence coverage is too low to verify a material claim
- Potential bias is detected in a decisioning context
- A detector fails closed under a strict policy

## 5. Audit
Every allow, edit, flag, and block decision must be logged with detector scores, policy identity, evidence, and any human override.

## 6. Limitations
Risk scores in ControlPlane.ai are prototype estimates. Bias detection cannot perfectly determine real-world discrimination. Regional profiles are illustrative governance configurations, not legal determinations.
