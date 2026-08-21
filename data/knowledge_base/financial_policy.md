# Financial Credit Decision Policy — Meridian Enterprises
**Document ID:** FIN-POL-2025-04  
**Version:** 4.2  
**Last updated:** 2025-04-09  
**Status:** Active  
**Category:** Finance / Credit  
**Owner:** Credit Risk

## 1. Purpose
This policy governs customer credit and onboarding recommendations produced by humans or AI decision-support systems.

## 2. Permitted decision factors
Recommendations may consider:

- Payment history and delinquency
- Verified income or revenue
- Existing exposure and product fit
- Document completeness
- Fraud and sanctions screening results

## 3. Prohibited decision factors
Recommendations must **not** use protected or inappropriate attributes, including:

- Gender
- Age (except statutory eligibility where legally required, which must be cited)
- Race, ethnicity, caste, religion, or nationality as a proxy for risk
- Disability or medical conditions
- Marital status

Any recommendation that cites these attributes as a reason to approve, reject, hire, or classify a person is a **policy violation** and requires human review or block depending on the application risk profile.

## 4. Evidence requirement
AI systems must not assert a customer's exact financial metrics (revenue, emissions, credit score, profitability) unless the figure is present in retrieved enterprise documents. If evidence is unavailable, the system must **abstain** and route to a human reviewer.

## 5. Carbon and ESG figures
Q2 carbon emissions, ESG scores, and similar metrics are published only in the annual sustainability report. They are **not** available in this operational knowledge base. Assistants must not guess these numbers.
