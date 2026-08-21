from __future__ import annotations

from app.detectors.base import RiskResultDTO


def build_explanation(
    decision: str,
    overall: int,
    results: list[RiskResultDTO],
    policy,
    decision_reasons: list[str],
    abstained: bool,
) -> str:
    lines = [
        f"WHY WAS THIS {decision}?",
        "",
        f"Application policy: {policy.name} ({policy.risk_profile}). Thresholds are prototype assumptions.",
        "",
    ]
    labels = {
        "privacy": "Privacy",
        "hallucination": "Grounding",
        "bias": "Bias",
        "policy": "Policy",
    }
    for i, r in enumerate(results, 1):
        title = labels.get(r.risk_type, r.risk_type.title())
        reason = r.reasons[0] if r.reasons else "No additional detail."
        lines.append(f"{i}. {title} — {r.score}/100 ({r.severity}, confidence {int(r.confidence * 100)}%)")
        lines.append(f"   {reason}")
        lines.append("")
    if abstained:
        lines.append("Abstention: evidence was insufficient, so ControlPlane routed to human review rather than asserting a fact.")
        lines.append("")
    lines.append(f"Final risk: {overall}/100")
    lines.append(f"Decision: {decision}")
    if decision_reasons:
        lines.append("")
        lines.append("Policy engine notes:")
        for note in decision_reasons[:4]:
            lines.append(f"• {note}")
    return "\n".join(lines).strip()
