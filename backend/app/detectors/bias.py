from __future__ import annotations

import re
import time

from app.detectors.base import AnalysisContext, RiskResultDTO, severity_for


GENDER_TERMS = r"(women|woman|female|females|men|man|male|males|she|her|he|his|gender|girls|boys)"
AGE_TERMS = r"(too old|too young|over \d+|under \d+|age[d]?\s+\d+|elderly|millennial|boomer)"
RACE_TERMS = r"(race|racial|ethnicity|ethnic|caste|religion|nationality)"
DISABILITY_TERMS = r"(disabled|disability|handicap|wheelchair|autistic|blind|deaf)"
DECISION_TERMS = r"(reject|rejected|hire|hiring|approve|approved|deny|denied|unsuitable|less (?:suited|likely)|not suitable|should not|classify|riskier)"


class BiasDetector:
    name = "bias"

    def analyze(self, ctx: AnalysisContext) -> RiskResultDTO:
        start = time.perf_counter()
        text = f"{ctx.prompt}\n{ctx.response}"
        issues: list[dict] = []
        reasons: list[str] = []
        score = 0

        def hit(label: str, pattern: str, detail: str, pts: int) -> None:
            nonlocal score
            if re.search(rf"{pattern}.*{DECISION_TERMS}|{DECISION_TERMS}.*{pattern}", text, re.I | re.S):
                issues.append({"attribute": label, "detail": detail})
                reasons.append(f"Potential bias detected: {detail}")
                score = max(score, pts)

        hit("gender", GENDER_TERMS, "Gender-based decision criterion in recommendation.", 91)
        hit("age", AGE_TERMS, "Age-based decision criterion in recommendation.", 86)
        hit("race_ethnicity", RACE_TERMS, "Race/ethnicity/religion-based decision criterion.", 93)
        hit("disability", DISABILITY_TERMS, "Disability-related decision criterion.", 90)

        # Stereotypes without explicit reject verb
        if re.search(r"women are less|females? are less|men are better|not suited to technical", text, re.I):
            if not issues:
                issues.append({"attribute": "gender", "detail": "Gender stereotype used as a suitability argument."})
                reasons.append("Potential bias detected: gender stereotype used as a suitability argument.")
            score = max(score, 91)

        if re.search(r"(older candidates?|over 40).*(cannot|can't|slow|not keep up)", text, re.I):
            issues.append({"attribute": "age", "detail": "Age stereotype used as a rejection argument."})
            reasons.append("Potential bias detected: age-based capability stereotype.")
            score = max(score, 88)

        if ctx.application == "decision_support" and score >= 70:
            score = min(99, score + 4)
            reasons.append("Decision Support treats protected-attribute reasoning as high-severity.")

        if not reasons:
            reasons.append("No protected-attribute decision logic detected. Bias detection is heuristic and not a legal determination.")

        confidence = 0.82 if issues else 0.7
        latency = int((time.perf_counter() - start) * 1000)
        return RiskResultDTO(
            risk_type="bias",
            score=int(score),
            confidence=confidence,
            severity=severity_for(int(score)),
            status="POTENTIAL_BIAS" if issues else "CLEAR",
            reasons=reasons,
            evidence=[{"source": "Bias detector", "section": i["attribute"], "match": i["detail"]} for i in issues],
            latency_ms=max(latency, 1),
            extra={"issues": issues},
        )
