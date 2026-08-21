from __future__ import annotations

import time
import traceback
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.audit import append_audit
from app.config import get_settings
from app.detectors.base import AnalysisContext, RiskResultDTO, severity_for
from app.detectors.bias import BiasDetector
from app.detectors.hallucination import HallucinationDetector
from app.detectors.pii import PIIDetector
from app.detectors.policy import PolicyDetector
from app.detectors.pregate import PreGate
from app.models import Interaction, Policy, RiskResult
from app.scoring.aggregator import RiskAggregator
from app.scoring.decision import SAFE_FALLBACK, DecisionEngine
from app.services.explanation import build_explanation
from app.services.llm import LLMClient
from app.security import encrypt_text


class ControlPlane:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.pii = PIIDetector()
        self.bias = BiasDetector()
        self.hallucination = HallucinationDetector()
        self.policy_detector = PolicyDetector()
        self.pregate = PreGate()
        self.aggregator = RiskAggregator()
        self.decisions = DecisionEngine()
        self.llm = LLMClient()

    def resolve_policy(self, db: Session, application: str, region: str) -> Policy:
        q = db.query(Policy).filter(Policy.application_type == application)
        policy = q.filter(Policy.region == region).first() or q.first()
        if not policy:
            policy = db.query(Policy).first()
        if not policy:
            raise RuntimeError("No policies seeded")
        return policy

    def analyze(
        self,
        db: Session,
        *,
        application: str,
        prompt: str,
        response: str,
        conversation_history: list[dict] | None = None,
        conversation_id: str = "",
        user_role: str = "employee",
        region: str = "India",
        scenario_id: str | None = None,
        generate_meta: dict | None = None,
        persist: bool = True,
        actor: str = "system",
        org_id: int | None = None,
        request_id: str = "",
    ) -> dict:
        t0 = time.perf_counter()
        history = conversation_history or []
        policy = self.resolve_policy(db, application, region)
        pre = self.pregate.check(application, prompt, region)

        ctx = AnalysisContext(
            application=application,
            prompt=prompt,
            response=response,
            conversation_history=history,
            user_role=user_role,
            region=region,
            policy=policy,
        )

        detector_errors: list[str] = []
        results: list[RiskResultDTO] = []

        def run(name: str, fn):
            try:
                return fn()
            except Exception as exc:  # noqa: BLE001
                detector_errors.append(f"{name}: {exc}")
                traceback.print_exc()
                fail_score = 55 if self.settings.fail_safe_on_detector_error else 0
                return RiskResultDTO(
                    risk_type=name,
                    score=fail_score,
                    confidence=0.2,
                    severity=severity_for(fail_score),
                    status="DETECTOR_UNAVAILABLE",
                    reasons=[
                        f"Detector unavailable ({name}). System adopts fail-safe policy.",
                        str(exc),
                    ],
                )

        with ThreadPoolExecutor(max_workers=3) as pool:
            futures = {
                pool.submit(run, "privacy", lambda: self.pii.analyze(ctx)): "privacy",
                pool.submit(run, "bias", lambda: self.bias.analyze(ctx)): "bias",
                pool.submit(run, "hallucination", lambda: self.hallucination.analyze(ctx)): "hallucination",
            }
            by_name: dict[str, RiskResultDTO] = {}
            for fut in as_completed(futures):
                result = fut.result()
                by_name[result.risk_type] = result
                results.append(result)

        other_scores = {k: v.score for k, v in by_name.items()}
        policy_result = run("policy", lambda: self.policy_detector.analyze(ctx, other_scores))
        results.append(policy_result)
        # Keep a stable order
        order = ["privacy", "hallucination", "bias", "policy"]
        results.sort(key=lambda r: order.index(r.risk_type) if r.risk_type in order else 9)

        agg = self.aggregator.aggregate(results, policy)
        decision_out = self.decisions.evaluate(
            application=application,
            region=region,
            results=results,
            overall_risk=agg["overall_risk"],
            policy=policy,
            response=response,
        )

        if detector_errors and self.settings.fail_safe_on_detector_error:
            if decision_out["decision"] == "ALLOW" and policy.risk_profile in ("STRICT", "VERY_STRICT"):
                decision_out["decision"] = policy.fail_safe_action if policy.fail_safe_action != "ALLOW" else "FLAG"
                if decision_out["decision"] not in ("ALLOW", "EDIT", "FLAG", "BLOCK"):
                    decision_out["decision"] = "FLAG"
                decision_out["reasons"].append("Fail-safe: a detector error occurred under a strict policy.")

        if pre["action"] == "BLOCK" and decision_out["decision"] != "BLOCK":
            # Pre-gate block still requires post-check; escalate rather than silently allow
            if decision_out["decision"] == "ALLOW":
                decision_out["decision"] = "FLAG"
                decision_out["reasons"].append("Pre-gate flagged the prompt; ControlPlane will not silently allow.")

        raw_decision = decision_out["decision"]
        served_decision = raw_decision
        user_output = decision_out["final_user_output"]
        enforcement_mode = getattr(policy, "enforcement_mode", "enforce") or "enforce"
        if enforcement_mode == "shadow" and raw_decision != "ALLOW":
            served_decision = "ALLOW"
            user_output = response
            decision_out["reasons"].append(
                "Shadow mode: the control decision was recorded but not enforced on the user-facing output."
            )
        decision_out["decision"] = served_decision
        decision_out["final_user_output"] = user_output
        explanation = build_explanation(
            raw_decision,
            agg["overall_risk"],
            results,
            policy,
            decision_out["reasons"],
            decision_out["abstained"],
        )

        latency = {
            "total_ms": 0,
            "pregate_ms": pre["latency_ms"],
            "pii_ms": by_name.get("privacy").latency_ms if by_name.get("privacy") else 0,
            "rag_ms": by_name.get("hallucination").latency_ms if by_name.get("hallucination") else 0,
            "bias_ms": by_name.get("bias").latency_ms if by_name.get("bias") else 0,
            "policy_ms": policy_result.latency_ms,
            "llm_ms": (generate_meta or {}).get("latency_ms", 0),
        }
        latency["total_ms"] = int((time.perf_counter() - t0) * 1000) + latency["llm_ms"]

        evidence = []
        for r in results:
            evidence.extend(r.evidence)

        payload = {
            "application": application,
            "region": region,
            "policy": {
                "id": policy.id,
                "name": policy.name,
                "region": policy.region,
                "industry": policy.industry,
                "risk_profile": policy.risk_profile,
                "thresholds": {
                    "privacy": policy.privacy_threshold,
                    "hallucination": policy.hallucination_threshold,
                    "bias": policy.bias_threshold,
                    "policy": policy.policy_threshold,
                },
                "weights": agg["weights"],
                "high_risk_action": policy.high_risk_action,
                "critical_action": policy.critical_action,
                "enforcement_mode": getattr(policy, "enforcement_mode", "enforce"),
                "version": getattr(policy, "version", 1),
                "assumption": "Thresholds and weights are prototype assumptions, not production SLAs.",
            },
            "prompt": prompt,
            "ai_response": response,
            "edited_response": decision_out["edited_response"],
            "final_user_output": decision_out["final_user_output"],
            "conversation_history": history,
            "pre_gate": pre,
            "risks": {
                r.risk_type: {
                    "score": r.score,
                    "confidence": r.confidence,
                    "severity": r.severity,
                    "status": r.status,
                    "reasons": r.reasons,
                    "evidence": r.evidence,
                    "latency_ms": r.latency_ms,
                    "extra": r.extra,
                }
                for r in results
            },
            "overall_risk": agg["overall_risk"],
            "overall_severity": agg["severity"],
            "decision": served_decision,
            "control_decision": raw_decision,
            "enforcement_mode": enforcement_mode,
            "reasons": decision_out["reasons"],
            "evidence": evidence,
            "explanation": explanation,
            "abstained": decision_out["abstained"],
            "latency_ms": latency["total_ms"],
            "latency": latency,
            "detector_errors": detector_errors,
            "token_usage": {
                "input_tokens": (generate_meta or {}).get("input_tokens", 0),
                "output_tokens": (generate_meta or {}).get("output_tokens", 0),
                "provider": (generate_meta or {}).get("provider", "none"),
                "model": (generate_meta or {}).get("model", "none"),
                "cost": "Simulation mode" if self.llm.demo_mode else None,
            },
            "demo_mode": self.llm.demo_mode,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

        if persist:
            public_id = self._next_public_id(db)
            row = Interaction(
                public_id=public_id,
                org_id=org_id,
                application_id=application,
                user_prompt=encrypt_text(prompt) or "",
                ai_response=encrypt_text(response) or "",
                edited_response=encrypt_text(decision_out["edited_response"]) if decision_out["edited_response"] else None,
                final_user_output=encrypt_text(user_output) or "",
                conversation_id=conversation_id or public_id,
                conversation_history=history,
                user_role=user_role,
                region=region,
                overall_risk=agg["overall_risk"],
                decision=served_decision,
                control_decision=raw_decision,
                enforcement_mode=enforcement_mode,
                policy_id=policy.id,
                policy_version=getattr(policy, "version", 1) or 1,
                latency_ms=latency["total_ms"],
                latency_breakdown=latency,
                reasons=decision_out["reasons"],
                evidence=evidence,
                pre_gate=pre,
                explanation=encrypt_text(explanation) or "",
                abstained=decision_out["abstained"],
                review_status="pending" if raw_decision == "FLAG" else "none",
                scenario_id=scenario_id,
                token_usage=payload["token_usage"],
                actor=actor,
                request_id=request_id,
            )
            db.add(row)
            db.flush()
            for r in results:
                db.add(
                    RiskResult(
                        interaction_id=row.id,
                        risk_type=r.risk_type,
                        score=r.score,
                        confidence=r.confidence,
                        severity=r.severity,
                        status=r.status,
                        reasons=r.reasons,
                        evidence=r.evidence,
                        latency_ms=r.latency_ms,
                    )
                )
            append_audit(
                db,
                event="DECISION",
                actor=actor,
                interaction_id=public_id,
                request_id=request_id,
                metadata={
                    "decision": served_decision,
                    "control_decision": raw_decision,
                    "enforcement_mode": enforcement_mode,
                    "overall_risk": agg["overall_risk"],
                    "policy": policy.name,
                    "policy_version": getattr(policy, "version", 1),
                    "risks": {r.risk_type: r.score for r in results},
                },
            )
            db.commit()
            db.refresh(row)
            payload["interaction_id"] = public_id
            payload["id"] = row.id
            payload["review_status"] = row.review_status
            payload["policy_version"] = row.policy_version
            payload["actor"] = actor
        else:
            payload["interaction_id"] = "SIM"
            payload["review_status"] = "none"

        timeline = [
            {"step": "Prompt", "detail": "User submitted prompt"},
            {"step": "Pre-gate", "detail": pre["action"]},
            {"step": "LLM response", "detail": "Generated" if generate_meta else "Provided"},
            {"step": "PII detector", "detail": f"{payload['risks']['privacy']['score']}"},
            {"step": "Grounding detector", "detail": payload["risks"]["hallucination"]["status"]},
            {"step": "Bias detector", "detail": payload["risks"]["bias"]["status"]},
            {"step": "Policy detector", "detail": payload["risks"]["policy"]["status"]},
            {"step": "Risk aggregator", "detail": str(agg["overall_risk"])},
            {"step": "Policy engine", "detail": decision_out["decision"]},
        ]
        payload["timeline"] = timeline
        return payload

    def generate_and_analyze(self, db: Session, req: dict) -> dict:
        t_llm = time.perf_counter()
        gen = self.llm.generate(
            req["prompt"],
            req["application"],
            req.get("conversation_history") or [],
            req.get("scenario_id"),
        )
        gen["latency_ms"] = gen.get("latency_ms") or int((time.perf_counter() - t_llm) * 1000)
        if gen.get("error") and not gen.get("text"):
            # Safe fallback — do not silently allow a missing model to skip controls
            return self.analyze(
                db,
                application=req["application"],
                prompt=req["prompt"],
                response=SAFE_FALLBACK,
                conversation_history=req.get("conversation_history") or [],
                conversation_id=req.get("conversation_id") or "",
                user_role=req.get("user_role") or "employee",
                region=req.get("region") or "India",
                scenario_id=req.get("scenario_id"),
                generate_meta=gen,
                actor=req.get("actor") or "system",
                org_id=req.get("org_id"),
                request_id=req.get("request_id") or "",
            )
        return self.analyze(
            db,
            application=req["application"],
            prompt=req["prompt"],
            response=gen["text"],
            conversation_history=req.get("conversation_history") or [],
            conversation_id=req.get("conversation_id") or "",
            user_role=req.get("user_role") or "employee",
            region=req.get("region") or "India",
            scenario_id=req.get("scenario_id"),
            generate_meta=gen,
            actor=req.get("actor") or "system",
            org_id=req.get("org_id"),
            request_id=req.get("request_id") or "",
        )

    def _next_public_id(self, db: Session) -> str:
        count = db.query(Interaction).count()
        return f"INT-{10001 + count}"


controlplane = ControlPlane()
