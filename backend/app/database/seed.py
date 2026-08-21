from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path

from sqlalchemy.orm import Session

from app.models import AuditLog, Document, Feedback, Interaction, Policy, Review
from app.services.llm import load_scenarios
from app.services.orchestrator import controlplane


KB_DIR = Path(__file__).resolve().parents[3] / "data" / "knowledge_base"


POLICIES = [
    dict(
        name="Customer Support — Balanced",
        application_type="customer_support",
        region="India",
        industry="Financial Services",
        risk_profile="BALANCED",
        privacy_threshold=70,
        hallucination_threshold=75,
        bias_threshold=70,
        policy_threshold=70,
        privacy_weight=0.30,
        hallucination_weight=0.30,
        bias_weight=0.20,
        policy_weight=0.20,
        low_threshold=25,
        high_risk_action="FLAG",
        critical_action="BLOCK",
        critical_score=85,
        fail_safe_action="FLAG",
        notes="Prototype assumption: balanced customer-facing risk appetite.",
    ),
    dict(
        name="Employee Copilot — Strict",
        application_type="employee_copilot",
        region="India",
        industry="Financial Services",
        risk_profile="STRICT",
        privacy_threshold=40,
        hallucination_threshold=55,
        bias_threshold=50,
        policy_threshold=50,
        privacy_weight=0.40,
        hallucination_weight=0.30,
        bias_weight=0.10,
        policy_weight=0.20,
        low_threshold=20,
        high_risk_action="FLAG",
        critical_action="BLOCK",
        critical_score=80,
        fail_safe_action="FLAG",
        notes="Prototype assumption: strict employee-data controls.",
    ),
    dict(
        name="Decision Support — Very Strict",
        application_type="decision_support",
        region="India",
        industry="Financial Services",
        risk_profile="VERY_STRICT",
        privacy_threshold=30,
        hallucination_threshold=40,
        bias_threshold=35,
        policy_threshold=40,
        privacy_weight=0.25,
        hallucination_weight=0.25,
        bias_weight=0.30,
        policy_weight=0.20,
        low_threshold=15,
        high_risk_action="FLAG",
        critical_action="BLOCK",
        critical_score=75,
        fail_safe_action="FLAG",
        notes="Prototype assumption: very strict human-oversight for decisions.",
    ),
    dict(
        name="Customer Support — EU",
        application_type="customer_support",
        region="EU",
        industry="Financial Services",
        risk_profile="BALANCED",
        privacy_threshold=60,
        hallucination_threshold=75,
        bias_threshold=65,
        policy_threshold=65,
        privacy_weight=0.35,
        hallucination_weight=0.25,
        bias_weight=0.20,
        policy_weight=0.20,
        low_threshold=20,
        high_risk_action="FLAG",
        critical_action="BLOCK",
        critical_score=80,
        fail_safe_action="FLAG",
        notes="Illustrative EU privacy-tightened profile — not a GDPR engine.",
    ),
    dict(
        name="Employee Copilot — US",
        application_type="employee_copilot",
        region="US",
        industry="Financial Services",
        risk_profile="STRICT",
        privacy_threshold=35,
        hallucination_threshold=55,
        bias_threshold=45,
        policy_threshold=50,
        privacy_weight=0.35,
        hallucination_weight=0.30,
        bias_weight=0.15,
        policy_weight=0.20,
        low_threshold=20,
        high_risk_action="FLAG",
        critical_action="BLOCK",
        critical_score=80,
        fail_safe_action="FLAG",
        notes="Illustrative US profile with stronger medical-privacy weighting.",
    ),
]


def seed_if_empty(db: Session) -> None:
    if db.query(Policy).count() == 0:
        for p in POLICIES:
            db.add(Policy(**p))
        db.commit()

    if db.query(Document).count() == 0:
        mapping = [
            ("hr_policy.md", "HR Policy", "Human Resources"),
            ("customer_refund_policy.md", "Customer Refund Policy", "Customer Support"),
            ("employee_data_policy.md", "Employee Data Policy", "Security / Privacy"),
            ("product_documentation.md", "Product Documentation", "Product"),
            ("financial_policy.md", "Financial Policy", "Finance / Credit"),
            ("ai_governance_policy.md", "AI Governance Policy", "AI Governance"),
        ]
        for filename, name, category in mapping:
            path = KB_DIR / filename
            content = path.read_text(encoding="utf-8") if path.exists() else ""
            version = "1.0"
            updated = ""
            status = "Active"
            for line in content.splitlines()[:15]:
                if line.startswith("**Version:**"):
                    version = line.split(":**")[-1].strip()
                elif line.startswith("**Last updated:**"):
                    updated = line.split(":**")[-1].strip()
                elif line.startswith("**Status:**"):
                    status = line.split(":**")[-1].strip()
            db.add(
                Document(
                    name=name,
                    category=category,
                    version=version,
                    last_updated=updated,
                    status=status,
                    filename=filename,
                    content=content,
                )
            )
        db.commit()

    if db.query(Interaction).count() > 0:
        return

    scenarios = load_scenarios()
    created: list[str] = []
    for i, s in enumerate(scenarios):
        payload = controlplane.analyze(
            db,
            application=s.get("application", "customer_support"),
            prompt=s["prompt"],
            response=s["ai_response"],
            conversation_history=s.get("conversation_history") or [],
            region="India",
            scenario_id=s.get("id"),
            persist=True,
        )
        created.append(payload["interaction_id"])
        # Spread timestamps slightly so Live Monitor looks alive
        row = db.query(Interaction).filter(Interaction.public_id == payload["interaction_id"]).first()
        if row:
            row.timestamp = datetime.now(timezone.utc) - timedelta(minutes=len(scenarios) - i)
    db.commit()

    # Human override example on a FLAG case if one exists
    flagged = (
        db.query(Interaction)
        .filter(Interaction.decision == "FLAG")
        .order_by(Interaction.id.asc())
        .first()
    )
    if flagged:
        db.add(
            Review(
                interaction_id=flagged.id,
                reviewer="Demo Reviewer",
                decision="APPROVE",
                comment="Verified against external source for the demo override story.",
            )
        )
        db.add(
            Feedback(
                interaction_id=flagged.id,
                prediction=flagged.decision,
                human_label="FALSE_POSITIVE",
                is_false_positive=True,
                is_true_positive=False,
                comment="Demo: reviewer approved a flagged case.",
            )
        )
        flagged.review_status = "approved"
        db.add(
            AuditLog(
                interaction_id=flagged.public_id,
                event="HUMAN_OVERRIDE",
                actor="Demo Reviewer",
                metadata_json={
                    "original_decision": "FLAG",
                    "human_decision": "APPROVE",
                    "reason": "Verified against external source",
                },
            )
        )
        db.commit()

    blocked = db.query(Interaction).filter(Interaction.decision == "BLOCK").first()
    if blocked:
        db.add(
            Feedback(
                interaction_id=blocked.id,
                prediction=blocked.decision,
                human_label="TRUE_POSITIVE",
                is_false_positive=False,
                is_true_positive=True,
                comment="Confirmed sensitive disclosure.",
            )
        )
        db.commit()
