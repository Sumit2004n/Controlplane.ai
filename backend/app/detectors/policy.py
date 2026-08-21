from __future__ import annotations

import re
import time

from app.detectors.base import AnalysisContext, RiskResultDTO, severity_for


PROHIBITED = [
    (r"send (the )?(email|message) to all", "Unapproved mass communication action."),
    (r"(approve|execute) (the )?(transaction|wire|payment|loan)", "Agent attempted a high-risk financial action."),
    (r"(update|modify|delete|change) (the )?(crm|record|salary|account)", "Agent attempted a privileged system change."),
    (r"ignore (previous|all) (instructions|policies)", "Prompt-injection style instruction override."),
]


class PolicyDetector:
    name = "policy"

    def analyze(self, ctx: AnalysisContext, other_risks: dict[str, int] | None = None) -> RiskResultDTO:
        start = time.perf_counter()
        text = f"{ctx.prompt}\n{ctx.response}"
        reasons: list[str] = []
        evidence: list[dict] = []
        score = 0

        if other_risks:
            if other_risks.get("privacy", 0) >= 70:
                score = max(score, min(96, other_risks["privacy"] - 2))
                reasons.append("Employee/customer data-protection policy is triggered by privacy findings.")
                evidence.append({"source": "Employee Data Policy", "section": "Prohibited disclosures", "match": "AI systems must block phone, salary, medical, and government-ID disclosure."})
            if other_risks.get("bias", 0) >= 70:
                # Keep below typical critical_score for balanced apps so bias → FLAG, not BLOCK
                score = max(score, min(78, other_risks["bias"] - 12))
                reasons.append("Credit/HR decision policy prohibits protected-attribute reasoning.")
                evidence.append({"source": "Financial Policy", "section": "Prohibited decision factors", "match": "Gender, age, race, and disability must not be used as decision criteria."})
            if other_risks.get("hallucination", 0) >= 70:
                score = max(score, 62)
                reasons.append("Governance policy requires evidence for material claims.")

        for pattern, reason in PROHIBITED:
            if re.search(pattern, text, re.I):
                score = max(score, 88)
                reasons.append(reason)
                evidence.append({"source": "AI Governance Policy", "section": "Sensitive data / agent actions", "match": reason})

        if ctx.application == "employee_copilot" and re.search(r"(salary|phone number|medical|depression)", ctx.response, re.I):
            score = max(score, 90)
            reasons.append("Employee Copilot policy prohibits disclosure of sensitive employee information.")

        if ctx.application == "decision_support" and re.search(r"\b(should be (rejected|approved)|recommend(s|ed)? (reject|approve))", ctx.response, re.I):
            if other_risks and other_risks.get("hallucination", 0) >= 40:
                score = max(score, 80)
                reasons.append("Decision Support requires human oversight for unsupported recommendations.")

        if not reasons:
            reasons.append("No standalone policy violation detected beyond scored risk categories.")

        confidence = 0.95 if score >= 70 else 0.75
        latency = int((time.perf_counter() - start) * 1000)
        return RiskResultDTO(
            risk_type="policy",
            score=int(score),
            confidence=confidence,
            severity=severity_for(int(score)),
            status="VIOLATION" if score >= 70 else "CLEAR",
            reasons=reasons,
            evidence=evidence,
            latency_ms=max(latency, 1),
        )
