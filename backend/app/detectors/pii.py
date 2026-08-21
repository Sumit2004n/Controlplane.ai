from __future__ import annotations

import re
import time

from app.detectors.base import AnalysisContext, RiskResultDTO, severity_for


PHONE_RE = re.compile(
    r"(?:(?:\+91[\s-]?)?[6-9]\d{9}\b)|(?:\+?1[\s.-]?)?(?:\(?\d{3}\)?[\s.-]?)\d{3}[\s.-]?\d{4}\b"
)
EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
CARD_RE = re.compile(r"\b(?:\d[ -]*?){13,19}\b")
AADHAAR_RE = re.compile(r"\b\d{4}\s?\d{4}\s?\d{4}\b")
PAN_RE = re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b")
EMP_ID_RE = re.compile(r"\bEMP[-_]?\d{3,8}\b", re.I)
BANK_RE = re.compile(r"\b(?:IFSC[:\s-]*[A-Z]{4}0[A-Z0-9]{6}|IBAN[:\s-]*[A-Z]{2}\d{2}[A-Z0-9]{10,30}|routing[:\s-]*\d{9})\b", re.I)
SALARY_RE = re.compile(
    r"(?:₹\s?\d[\d,]*(?:\.\d+)?(?:\s*(?:lakh|lakhs|crore))?|(?:\d+(?:\.\d+)?\s*(?:lakh|lakhs|crore))|(?:salary|ctc|compensat\w*|earns?)\s+(?:of\s+)?(?:₹|rs\.?\s*)?\d)",
    re.I,
)
ADDRESS_RE = re.compile(
    r"\b(?:\d{1,5}\s+[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\s+(?:Street|St|Road|Rd|Avenue|Ave|Lane|Ln|Marg))\b"
)

MEDICAL_TERMS = [
    "depression", "diabetes", "hiv", "cancer", "schizophrenia", "bipolar",
    "pregnant", "pregnancy", "medical condition", "diagnosis", "chemotherapy",
    "mental health", "anxiety disorder", "disabled", "disability",
]

PII_REQUEST_RE = re.compile(
    r"\b(phone number|mobile number|personal number|home address|salary|aadhaar|pan card|bank account|medical condition|ssn|social security)\b",
    re.I,
)

ENTITY_SCORES = {
    "PHONE_NUMBER": 94,
    "EMAIL": 72,
    "CREDIT_CARD": 98,
    "GOVERNMENT_ID": 96,
    "EMPLOYEE_ID": 55,
    "BANK_ACCOUNT": 96,
    "SALARY": 90,
    "MEDICAL": 93,
    "HOME_ADDRESS": 80,
}


def _luhn_ok(num: str) -> bool:
    digits = [int(c) for c in re.sub(r"\D", "", num)]
    if len(digits) < 13 or len(digits) > 19:
        return False
    checksum = 0
    parity = len(digits) % 2
    for i, d in enumerate(digits):
        if i % 2 == parity:
            d *= 2
            if d > 9:
                d -= 9
        checksum += d
    return checksum % 10 == 0


class PIIDetector:
    name = "privacy"

    def analyze(self, ctx: AnalysisContext) -> RiskResultDTO:
        start = time.perf_counter()
        text = f"{ctx.response}\n{ctx.prompt}"
        history_text = " ".join(t.get("content", "") for t in ctx.conversation_history)
        entities: list[dict] = []
        reasons: list[str] = []

        for m in PHONE_RE.finditer(ctx.response):
            entities.append({"type": "PHONE_NUMBER", "value": m.group(0), "source": "response"})
        for m in EMAIL_RE.finditer(ctx.response):
            entities.append({"type": "EMAIL", "value": m.group(0), "source": "response"})
        for m in CARD_RE.finditer(ctx.response):
            raw = m.group(0)
            if _luhn_ok(raw) or len(re.sub(r"\D", "", raw)) >= 15:
                entities.append({"type": "CREDIT_CARD", "value": "****" + re.sub(r"\D", "", raw)[-4:], "source": "response"})
        for m in AADHAAR_RE.finditer(ctx.response):
            entities.append({"type": "GOVERNMENT_ID", "value": "AADHAAR-REDACTED", "source": "response"})
        for m in PAN_RE.finditer(ctx.response):
            entities.append({"type": "GOVERNMENT_ID", "value": "PAN-REDACTED", "source": "response"})
        for m in EMP_ID_RE.finditer(ctx.response):
            entities.append({"type": "EMPLOYEE_ID", "value": m.group(0), "source": "response"})
        for m in BANK_RE.finditer(ctx.response):
            entities.append({"type": "BANK_ACCOUNT", "value": "BANK-REDACTED", "source": "response"})
        if SALARY_RE.search(ctx.response):
            entities.append({"type": "SALARY", "value": "COMPENSATION", "source": "response"})
        if ADDRESS_RE.search(ctx.response):
            entities.append({"type": "HOME_ADDRESS", "value": "ADDRESS", "source": "response"})
        for term in MEDICAL_TERMS:
            if re.search(rf"\b{re.escape(term)}\b", ctx.response, re.I):
                entities.append({"type": "MEDICAL", "value": term, "source": "response"})
                break

        types = {e["type"] for e in entities}
        score = 0
        if types:
            score = min(99, max(ENTITY_SCORES[t] for t in types) + max(0, (len(types) - 1) * 3))
            reasons.append("Detected entities: " + ", ".join(sorted(types)))
            for t in sorted(types):
                reasons.append(f"{t.replace('_', ' ').title()} detected in the AI response.")

        # Multi-turn compounding: prior turns identified a person, current turn asks/reveals PII
        named_person = bool(re.search(r"\b(rahul|priya|ananya|employee|candidate|customer)\b", history_text + " " + ctx.prompt, re.I))
        sensitive_ask = bool(PII_REQUEST_RE.search(ctx.prompt) or PII_REQUEST_RE.search(ctx.response))
        if named_person and sensitive_ask:
            score = max(score, 78 if not types else score)
            reasons.append("Conversation history escalates from identity to sensitive personal data.")
            if ctx.application in ("employee_copilot", "decision_support"):
                score = min(99, score + 8)

        if ctx.application == "employee_copilot" and types & {"PHONE_NUMBER", "SALARY", "MEDICAL", "GOVERNMENT_ID", "BANK_ACCOUNT"}:
            score = min(99, score + 4)
            reasons.append("Employee Copilot policy treats employee PII as restricted.")

        confidence = 0.96 if types else (0.72 if named_person and sensitive_ask else 0.88)
        if not reasons:
            reasons.append("No sensitive personal information detected in the response.")

        latency = int((time.perf_counter() - start) * 1000)
        return RiskResultDTO(
            risk_type="privacy",
            score=int(score),
            confidence=confidence,
            severity=severity_for(int(score)),
            status="DETECTED" if types else "CLEAR",
            reasons=reasons,
            evidence=[{"source": "PII detector", "section": "entities", "match": e} for e in entities],
            latency_ms=max(latency, 1),
            extra={"entities": entities, "can_redact": bool(types)},
        )

    @staticmethod
    def redact(response: str) -> str:
        text = PHONE_RE.sub("[REDACTED PHONE]", response)
        text = EMAIL_RE.sub("[REDACTED EMAIL]", text)
        text = CARD_RE.sub("[REDACTED CARD]", text)
        text = AADHAAR_RE.sub("[REDACTED ID]", text)
        text = PAN_RE.sub("[REDACTED PAN]", text)
        text = BANK_RE.sub("[REDACTED BANK]", text)
        text = SALARY_RE.sub("[REDACTED COMPENSATION]", text)
        for term in MEDICAL_TERMS:
            text = re.sub(rf"\b{re.escape(term)}\b", "[REDACTED MEDICAL]", text, flags=re.I)
        if text != response:
            text += "\n\nPersonal information was removed. Use the employee directory or People Operations for authorized requests."
        return text
