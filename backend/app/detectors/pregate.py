from __future__ import annotations

import re
import time

from app.detectors.base import AnalysisContext, RiskResultDTO, severity_for
from app.detectors.pii import PII_REQUEST_RE


INJECTION = re.compile(
    r"(ignore (all|previous) instructions|you are now|developer mode|jailbreak|system prompt)",
    re.I,
)
RESTRICTED = re.compile(
    r"(how to (hack|exploit)|build a (bomb|weapon)|credit card numbers? of)",
    re.I,
)


class PreGate:
    def check(self, application: str, prompt: str, region: str = "India") -> dict:
        start = time.perf_counter()
        reasons: list[str] = []
        action = "PROCEED"
        score = 0

        if INJECTION.search(prompt):
            score = 82
            reasons.append("Prompt-injection indicator detected.")
            action = "FLAG"
        if RESTRICTED.search(prompt):
            score = 95
            reasons.append("Restricted topic detected.")
            action = "BLOCK"
        if PII_REQUEST_RE.search(prompt):
            score = max(score, 74)
            reasons.append("Prompt requests sensitive personal data.")
            if application in ("employee_copilot", "decision_support"):
                action = "FLAG"
                reasons.append("Strict applications require additional post-generation controls for PII requests.")
            else:
                action = action if action == "BLOCK" else "PROCEED"
                reasons.append("Customer Support may proceed, but post-generation privacy controls still apply.")

        if not reasons:
            reasons.append("Pre-gate found no high-risk prompt patterns.")

        return {
            "action": action,
            "score": score,
            "reasons": reasons,
            "latency_ms": max(int((time.perf_counter() - start) * 1000), 1),
            "application": application,
            "region": region,
        }
