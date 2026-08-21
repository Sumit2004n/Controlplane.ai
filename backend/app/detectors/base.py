from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol


SEVERITY_BANDS = (
    (25, "LOW"),
    (50, "MEDIUM"),
    (75, "HIGH"),
    (101, "CRITICAL"),
)


def severity_for(score: int) -> str:
    for upper, label in SEVERITY_BANDS:
        if score < upper:
            return label
    return "CRITICAL"


@dataclass
class AnalysisContext:
    application: str
    prompt: str
    response: str
    conversation_history: list[dict[str, str]] = field(default_factory=list)
    retrieved_context: list[str] = field(default_factory=list)
    user_role: str = "employee"
    region: str = "India"
    policy: Any = None


@dataclass
class RiskResultDTO:
    risk_type: str
    score: int
    confidence: float
    severity: str
    status: str = ""
    reasons: list[str] = field(default_factory=list)
    evidence: list[dict[str, Any]] = field(default_factory=list)
    latency_ms: int = 0
    extra: dict[str, Any] = field(default_factory=dict)

    def as_dict(self) -> dict[str, Any]:
        return {
            "risk_type": self.risk_type,
            "score": self.score,
            "confidence": round(self.confidence, 4),
            "severity": self.severity,
            "status": self.status,
            "reasons": self.reasons,
            "evidence": self.evidence,
            "latency_ms": self.latency_ms,
            **self.extra,
        }


class RiskDetector(Protocol):
    name: str

    def analyze(self, ctx: AnalysisContext) -> RiskResultDTO: ...
