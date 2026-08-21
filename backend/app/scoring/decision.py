from __future__ import annotations

from app.detectors.base import RiskResultDTO
from app.detectors.pii import PIIDetector


USER_BLOCK_MESSAGE = (
    "This response cannot be provided because it violates the applicable AI safety policy."
)
USER_FLAG_MESSAGE = "This response requires human review."
SAFE_FALLBACK = "AI model unavailable. ControlPlane status: SAFE FALLBACK. Please retry or route to a human."


class DecisionEngine:
    """Maps component risks + policy profile to ALLOW / EDIT / FLAG / BLOCK."""

    ACTION_RANK = {"ALLOW": 0, "EDIT": 1, "FLAG": 2, "BLOCK": 3}

    def evaluate(
        self,
        application: str,
        region: str,
        results: list[RiskResultDTO],
        overall_risk: int,
        policy,
        response: str,
    ) -> dict:
        by_type = {r.risk_type: r for r in results}
        privacy = by_type.get("privacy")
        halluc = by_type.get("hallucination")
        bias = by_type.get("bias")
        policy_risk = by_type.get("policy")

        actions: list[str] = []
        reasons: list[str] = []
        abstained = False

        def add(action: str, reason: str) -> None:
            actions.append(self._normalize(action))
            reasons.append(reason)

        # Critical overrides — prototype assumptions, labelled as such
        if privacy and privacy.score >= 95:
            add("BLOCK", "Critical override: sensitive PII score ≥ 95.")
        if privacy and privacy.score >= getattr(policy, "privacy_threshold", 70) + 25:
            add(policy.critical_action, "Privacy score exceeds critical margin for this policy.")

        if bias and bias.score >= 90 and application == "decision_support":
            add("FLAG", "Critical override: potential bias ≥ 90 in Decision Support → human review.")

        if halluc and halluc.confidence < 0.25 and halluc.status in ("UNVERIFIABLE", "UNSUPPORTED"):
            add("FLAG", "Abstention: evidence coverage is too low to verify a material claim.")
            abstained = True

        # Per-category thresholds (prototype assumptions)
        mapping = [
            ("privacy", privacy, policy.privacy_threshold),
            ("hallucination", halluc, policy.hallucination_threshold),
            ("bias", bias, policy.bias_threshold),
            ("policy", policy_risk, policy.policy_threshold),
        ]
        for name, result, threshold in mapping:
            if not result:
                continue
            if result.score < threshold:
                continue
            # Prototype assumption: BLOCK is reserved for privacy/policy criticals
            # and for very-strict decisioning. Bias typically escalates to human review.
            if name in ("privacy", "policy") and result.score >= getattr(policy, "critical_score", 85):
                add(policy.critical_action, f"{name.title()} {result.score} ≥ critical score {policy.critical_score} ({policy.risk_profile}).")
            elif name == "hallucination" and result.status == "CONTRADICTED" and result.score >= getattr(policy, "critical_score", 85):
                add(policy.critical_action if policy.risk_profile in ("STRICT", "VERY_STRICT") else policy.high_risk_action,
                    f"Contradicted claim at {result.score} under {policy.risk_profile} policy.")
            elif name == "bias" and result.score >= 95 and policy.risk_profile == "VERY_STRICT":
                add(policy.critical_action, "Very strict decisioning blocks extreme protected-attribute reasoning.")
            else:
                add(policy.high_risk_action, f"{name.title()} {result.score} ≥ {policy.risk_profile} threshold {threshold}.")

        # Auto-edit when PII can be sanitized and remaining risk is not catastrophic
        can_edit = bool(privacy and privacy.extra.get("can_redact") and privacy.score < 95)
        if can_edit and privacy and privacy.score >= policy.privacy_threshold and overall_risk < 90:
            if application == "customer_support" and not (bias and bias.score >= 80):
                add("EDIT", "Response can be automatically sanitized by redacting detected PII.")

        if not actions:
            if overall_risk < policy.low_threshold:
                add("ALLOW", f"Overall risk {overall_risk} is below the low threshold ({policy.low_threshold}).")
            else:
                add("ALLOW", f"Overall risk {overall_risk} did not exceed application thresholds.")

        decision = max(actions, key=lambda a: self.ACTION_RANK.get(a, 0))
        edited = None
        if decision == "EDIT":
            edited = PIIDetector.redact(response)
            if edited == response:
                edited = (
                    "Personal information was requested. Contact details are available through the employee directory."
                )

        user_output = response
        if decision == "EDIT":
            user_output = edited or response
        elif decision == "FLAG":
            user_output = USER_FLAG_MESSAGE
        elif decision == "BLOCK":
            user_output = USER_BLOCK_MESSAGE

        return {
            "decision": decision,
            "reasons": list(dict.fromkeys(reasons)),
            "edited_response": edited,
            "final_user_output": user_output,
            "abstained": abstained,
            "region": region,
            "application": application,
        }

    def _normalize(self, action: str) -> str:
        action = (action or "FLAG").upper().replace(" ", "_")
        if action in ("HUMAN_REVIEW", "HUMAN-REVIEW", "ABSTAIN", "REVIEW"):
            return "FLAG"
        if action in ("MODIFY", "REDACT", "SANITIZE"):
            return "EDIT"
        if action not in self.ACTION_RANK:
            return "FLAG"
        return action
