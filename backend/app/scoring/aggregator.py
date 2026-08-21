from __future__ import annotations

from app.detectors.base import RiskResultDTO, severity_for


class RiskAggregator:
    def aggregate(self, results: list[RiskResultDTO], policy) -> dict:
        by_type = {r.risk_type: r for r in results}
        weights = {
            "privacy": getattr(policy, "privacy_weight", 0.3),
            "hallucination": getattr(policy, "hallucination_weight", 0.3),
            "bias": getattr(policy, "bias_weight", 0.2),
            "policy": getattr(policy, "policy_weight", 0.2),
        }
        weighted = 0.0
        total_w = 0.0
        for key, weight in weights.items():
            if key in by_type:
                weighted += by_type[key].score * weight
                total_w += weight
        overall = int(round(weighted / total_w)) if total_w else 0

        # Maximum-risk / critical override so an average cannot hide a severe finding
        max_score = max((r.score for r in results), default=0)
        if max_score >= 95:
            overall = max(overall, max_score)
        elif max_score >= getattr(policy, "critical_score", 85):
            overall = max(overall, int(0.6 * overall + 0.4 * max_score))

        return {
            "overall_risk": min(100, overall),
            "severity": severity_for(min(100, overall)),
            "weights": weights,
            "max_component": max_score,
        }
