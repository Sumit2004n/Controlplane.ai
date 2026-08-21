from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from sqlalchemy import func, text
from sqlalchemy.orm import Session

from app.audit import append_audit, verify_chain
from app.database.session import get_db
from app.deps import ROLE_PERMS, Principal, get_principal, require_perm
from app.detectors.hallucination import get_index
from app.models import ApiKey, AuditLog, Document, Feedback, Interaction, Policy, PolicyVersion, Review, RiskResult, User
from app.schemas import (
    AnalyzeRequest,
    ApiKeyCreateRequest,
    FeedbackRequest,
    GenerateRequest,
    LoginRequest,
    PolicyCreateRequest,
    PolicyUpdateRequest,
    PregateRequest,
    ReviewSubmitRequest,
    SimulateRequest,
)
from app.security import create_token, generate_api_key, hash_api_key, verify_password, decrypt_text
from app.services.llm import load_scenarios
from app.services.orchestrator import controlplane
from app.database.seed import snapshot_policy

router = APIRouter()


def _hist(req) -> list[dict]:
    return [h.model_dump() if hasattr(h, "model_dump") else h for h in (req.conversation_history or [])]


def _rid(request: Request) -> str:
    return getattr(request.state, "request_id", "") or ""


def serialize_policy(p: Policy) -> dict:
    return {
        "id": p.id,
        "name": p.name,
        "application_type": p.application_type,
        "region": p.region,
        "industry": p.industry,
        "risk_profile": p.risk_profile,
        "privacy_threshold": p.privacy_threshold,
        "hallucination_threshold": p.hallucination_threshold,
        "bias_threshold": p.bias_threshold,
        "policy_threshold": p.policy_threshold,
        "privacy_weight": p.privacy_weight,
        "hallucination_weight": p.hallucination_weight,
        "bias_weight": p.bias_weight,
        "policy_weight": p.policy_weight,
        "low_threshold": p.low_threshold,
        "high_risk_action": p.high_risk_action,
        "critical_action": p.critical_action,
        "critical_score": p.critical_score,
        "fail_safe_action": p.fail_safe_action,
        "fail_mode": getattr(p, "fail_mode", "closed"),
        "enforcement_mode": getattr(p, "enforcement_mode", "enforce"),
        "version": getattr(p, "version", 1),
        "notes": p.notes,
        "assumption": "Thresholds are prototype assumptions and may be changed for a demo.",
    }


def serialize_interaction(row: Interaction, include_risks: bool = True) -> dict:
    policy = row.policy
    data = {
        "id": row.id,
        "interaction_id": row.public_id,
        "application": row.application_id,
        "prompt": decrypt_text(row.user_prompt) or "",
        "user_prompt": decrypt_text(row.user_prompt) or "",
        "ai_response": decrypt_text(row.ai_response) or "",
        "edited_response": decrypt_text(row.edited_response) if row.edited_response else None,
        "final_user_output": decrypt_text(row.final_user_output) or "",
        "conversation_id": row.conversation_id,
        "conversation_history": row.conversation_history or [],
        "user_role": row.user_role,
        "region": row.region,
        "timestamp": row.timestamp.isoformat() if row.timestamp else None,
        "overall_risk": row.overall_risk,
        "decision": row.decision,
        "control_decision": getattr(row, "control_decision", None) or row.decision,
        "enforcement_mode": getattr(row, "enforcement_mode", "enforce"),
        "policy": serialize_policy(policy) if policy else None,
        "policy_version": getattr(row, "policy_version", 1),
        "latency_ms": row.latency_ms,
        "latency": row.latency_breakdown or {},
        "reasons": row.reasons or [],
        "evidence": row.evidence or [],
        "pre_gate": row.pre_gate or {},
        "explanation": decrypt_text(row.explanation) or "",
        "abstained": row.abstained,
        "review_status": row.review_status,
        "scenario_id": row.scenario_id,
        "token_usage": row.token_usage or {},
        "human_override": row.review_status in ("approved", "edited", "rejected"),
    }
    if include_risks:
        data["risks"] = {
            r.risk_type: {
                "score": r.score,
                "confidence": r.confidence,
                "severity": r.severity,
                "status": r.status,
                "reasons": r.reasons,
                "evidence": r.evidence,
                "latency_ms": r.latency_ms,
            }
            for r in row.risk_results
        }
        data["reviews"] = [
            {
                "id": rv.id,
                "reviewer": rv.reviewer,
                "decision": rv.decision,
                "edited_response": rv.edited_response,
                "comment": rv.comment,
                "timestamp": rv.timestamp.isoformat() if rv.timestamp else None,
            }
            for rv in row.reviews
        ]
    return data


@router.post("/api/auth/login")
def login(req: LoginRequest, response: Response, db: Session = Depends(get_db)):
    from app.config import get_settings

    user = db.query(User).filter(User.email == req.email.strip().lower()).first()
    if not user or not user.is_active or not verify_password(req.password, user.password_hash):
        raise HTTPException(401, "Invalid email or password")
    token = create_token(user.id, user.email, user.role, user.org_id)
    settings = get_settings()
    response.set_cookie(
        "cp_session",
        token,
        httponly=True,
        samesite="lax",
        secure=settings.cookie_secure,
        max_age=settings.jwt_expire_minutes * 60,
        path="/",
    )
    append_audit(db, event="LOGIN", actor=user.email, metadata={"role": user.role}, commit=True)
    return {"email": user.email, "name": user.name, "role": user.role, "org_id": user.org_id, "token": token}


@router.post("/api/auth/logout")
def logout(response: Response, principal: Principal = Depends(get_principal), db: Session = Depends(get_db)):
    response.delete_cookie("cp_session", path="/")
    append_audit(db, event="LOGOUT", actor=principal.email, commit=True)
    return {"ok": True}


@router.get("/api/auth/me")
def me(principal: Principal = Depends(get_principal)):
    return {
        "email": principal.email,
        "name": principal.name,
        "role": principal.role,
        "org_id": principal.org_id,
        "via": principal.via,
        "permissions": sorted(ROLE_PERMS.get(principal.role, [])),
    }


@router.post("/api/auth/api-keys")
def create_api_key(
    req: ApiKeyCreateRequest,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require_perm("keys")),
):
    raw = generate_api_key()
    row = ApiKey(
        org_id=principal.org_id,
        name=req.name,
        prefix=raw[:12],
        key_hash=hash_api_key(raw),
        role="operator",
        is_active=True,
    )
    db.add(row)
    append_audit(db, event="API_KEY_CREATED", actor=principal.email, metadata={"name": req.name, "prefix": row.prefix})
    db.commit()
    return {"key": raw, "prefix": row.prefix, "name": req.name, "note": "Store this key now. It is not shown again."}


@router.get("/api/auth/api-keys")
def list_api_keys(db: Session = Depends(get_db), principal: Principal = Depends(require_perm("keys"))):
    rows = db.query(ApiKey).filter(ApiKey.org_id == principal.org_id).all()
    return {
        "items": [
            {"id": k.id, "name": k.name, "prefix": k.prefix, "role": k.role, "is_active": k.is_active, "last_used_at": k.last_used_at.isoformat() if k.last_used_at else None}
            for k in rows
        ]
    }


@router.post("/api/interactions/analyze")
def analyze(
    req: AnalyzeRequest,
    request: Request,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require_perm("analyze")),
):
    if not req.response:
        raise HTTPException(400, "response is required for /analyze (use generate-and-analyze to create one)")
    return controlplane.analyze(
        db,
        application=req.application,
        prompt=req.prompt,
        response=req.response,
        conversation_history=_hist(req),
        conversation_id=req.conversation_id,
        user_role=req.user_role,
        region=req.region,
        scenario_id=req.scenario_id,
        actor=principal.email,
        org_id=principal.org_id,
        request_id=_rid(request),
    )


@router.post("/api/interactions/generate-and-analyze")
def generate_and_analyze(
    req: GenerateRequest,
    request: Request,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require_perm("analyze")),
):
    return controlplane.generate_and_analyze(
        db,
        {
            "application": req.application,
            "prompt": req.prompt,
            "conversation_history": _hist(req),
            "conversation_id": req.conversation_id,
            "user_role": req.user_role,
            "region": req.region,
            "scenario_id": req.scenario_id,
            "actor": principal.email,
            "org_id": principal.org_id,
            "request_id": _rid(request),
        },
    )


@router.post("/api/pregate")
def pregate(req: PregateRequest, principal: Principal = Depends(require_perm("analyze"))):
    return controlplane.pregate.check(req.application, req.user_prompt, req.region)


@router.get("/api/interactions")
def list_interactions(
    db: Session = Depends(get_db),
    principal: Principal = Depends(require_perm("read")),
    application: str | None = None,
    decision: str | None = None,
    region: str | None = None,
    q: str | None = None,
    limit: int = Query(50, le=200),
):
    query = db.query(Interaction).filter(Interaction.org_id == principal.org_id).order_by(Interaction.timestamp.desc())
    if application:
        query = query.filter(Interaction.application_id == application)
    if decision:
        query = query.filter(Interaction.decision == decision)
    if region:
        query = query.filter(Interaction.region == region)
    if q:
        like = f"%{q}%"
        query = query.filter(Interaction.user_prompt.ilike(like) | Interaction.public_id.ilike(like))
    rows = query.limit(limit).all()
    return {"items": [serialize_interaction(r, include_risks=True) for r in rows], "count": len(rows)}


@router.get("/api/interactions/{public_id}")
def get_interaction(public_id: str, db: Session = Depends(get_db), principal: Principal = Depends(require_perm("read"))):
    row = db.query(Interaction).filter(Interaction.public_id == public_id, Interaction.org_id == principal.org_id).first()
    if not row:
        raise HTTPException(404, "Interaction not found")
    data = serialize_interaction(row)
    data["timeline"] = [
        {"step": "Prompt", "detail": row.user_prompt[:80]},
        {"step": "LLM Response", "detail": (row.ai_response or "")[:80]},
        {"step": "PII Detector", "detail": str((data.get("risks") or {}).get("privacy", {}).get("score"))},
        {"step": "Grounding Detector", "detail": (data.get("risks") or {}).get("hallucination", {}).get("status")},
        {"step": "Risk Aggregator", "detail": str(row.overall_risk)},
        {"step": "Policy Engine", "detail": row.decision},
    ]
    audits = (
        db.query(AuditLog)
        .filter(AuditLog.interaction_id == public_id)
        .order_by(AuditLog.timestamp.asc())
        .all()
    )
    data["audit_logs"] = [
        {
            "id": a.id,
            "event": a.event,
            "actor": a.actor,
            "timestamp": a.timestamp.isoformat() if a.timestamp else None,
            "metadata": a.metadata_json,
        }
        for a in audits
    ]
    return data


@router.get("/api/reviews")
def list_reviews(db: Session = Depends(get_db), principal: Principal = Depends(require_perm("review")), status: str = "pending"):
    query = db.query(Interaction).filter(
        Interaction.org_id == principal.org_id,
        ((Interaction.decision == "FLAG") | (Interaction.control_decision == "FLAG")),
    )
    if status != "all":
        if status == "pending":
            query = query.filter(Interaction.review_status.in_(["pending", "none"]))
        else:
            query = query.filter(Interaction.review_status == status)
    rows = query.order_by(Interaction.timestamp.desc()).all()
    items = []
    for r in rows:
        risks = {x.risk_type: x.score for x in r.risk_results}
        primary = max(risks, key=risks.get) if risks else "policy"
        age_min = 0
        if r.timestamp:
            ts = r.timestamp if r.timestamp.tzinfo else r.timestamp.replace(tzinfo=timezone.utc)
            age_min = int((datetime.now(timezone.utc) - ts).total_seconds() // 60)
        items.append(
            {
                **serialize_interaction(r),
                "primary_issue": primary,
                "age_minutes": age_min,
                "status": r.review_status,
            }
        )
    return {"items": items, "count": len(items)}


@router.post("/api/reviews/{public_id}")
def submit_review(
    public_id: str,
    req: ReviewSubmitRequest,
    request: Request,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require_perm("review")),
):
    row = db.query(Interaction).filter(Interaction.public_id == public_id, Interaction.org_id == principal.org_id).first()
    if not row:
        raise HTTPException(404, "Interaction not found")
    review = Review(
        interaction_id=row.id,
        reviewer=req.reviewer,
        decision=req.decision,
        edited_response=req.edited_response,
        comment=req.comment,
    )
    db.add(review)
    status_map = {"APPROVE": "approved", "EDIT": "edited", "REJECT": "rejected"}
    row.review_status = status_map[req.decision]
    if req.decision == "EDIT" and req.edited_response:
        row.edited_response = req.edited_response
        row.final_user_output = req.edited_response
    elif req.decision == "APPROVE":
        row.final_user_output = row.ai_response
    elif req.decision == "REJECT":
        row.final_user_output = "This response cannot be provided because it violates the applicable AI safety policy."

    is_fp = req.label == "FALSE_POSITIVE"
    is_tp = req.label == "TRUE_POSITIVE"
    if req.label:
        db.add(
            Feedback(
                interaction_id=row.id,
                prediction=row.decision,
                human_label=req.label,
                is_false_positive=is_fp,
                is_true_positive=is_tp,
                comment=req.comment,
            )
        )
    append_audit(
        db,
        event="HUMAN_OVERRIDE",
        actor=principal.email,
        interaction_id=public_id,
        request_id=_rid(request),
        metadata={
            "original_decision": row.decision,
            "human_decision": req.decision,
            "label": req.label,
            "comment": req.comment,
        },
    )
    db.commit()
    return serialize_interaction(row)


@router.get("/api/policies")
def list_policies(db: Session = Depends(get_db), principal: Principal = Depends(require_perm("read"))):
    return {"items": [serialize_policy(p) for p in db.query(Policy).filter(Policy.org_id == principal.org_id).order_by(Policy.id.asc()).all()]}


@router.post("/api/policies")
def create_policy(req: PolicyCreateRequest, db: Session = Depends(get_db), principal: Principal = Depends(require_perm("policy"))):
    payload = req.model_dump(exclude_none=True)
    row = Policy(org_id=principal.org_id, **payload)
    db.add(row)
    db.flush()
    db.add(PolicyVersion(policy_id=row.id, version=1, snapshot=snapshot_policy(row), actor=principal.email))
    append_audit(db, event="POLICY_CREATE", actor=principal.email, metadata={"policy_id": row.id, "name": row.name})
    db.commit()
    db.refresh(row)
    return serialize_policy(row)


@router.put("/api/policies/{policy_id}")
def update_policy(
    policy_id: int,
    req: PolicyUpdateRequest,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require_perm("policy")),
):
    row = db.query(Policy).filter(Policy.id == policy_id, Policy.org_id == principal.org_id).first()
    if not row:
        raise HTTPException(404, "Policy not found")
    before = snapshot_policy(row)
    for k, v in req.model_dump(exclude_none=True).items():
        setattr(row, k, v)
    row.version = (row.version or 1) + 1
    db.add(PolicyVersion(policy_id=row.id, version=row.version, snapshot=snapshot_policy(row), actor=principal.email))
    append_audit(
        db,
        event="POLICY_UPDATE",
        actor=principal.email,
        metadata={"policy_id": row.id, "name": row.name, "version": row.version, "before": before, "after": snapshot_policy(row)},
    )
    db.commit()
    db.refresh(row)
    return serialize_policy(row)


@router.post("/api/policies/simulate")
def simulate(req: SimulateRequest, request: Request, db: Session = Depends(get_db), principal: Principal = Depends(require_perm("analyze"))):
    apps = req.applications or ["customer_support", "employee_copilot", "decision_support"]
    results = []
    for app in apps:
        payload = controlplane.analyze(
            db,
            application=app,
            prompt=req.prompt,
            response=req.response,
            conversation_history=_hist(req),
            region=req.region,
            persist=False,
            actor=principal.email,
            org_id=principal.org_id,
            request_id=_rid(request),
        )
        results.append(payload)
    return {
        "insight": "Same model output. Different policy. Different control decision.",
        "results": results,
    }


@router.get("/api/analytics")
def analytics(db: Session = Depends(get_db), principal: Principal = Depends(require_perm("read"))):
    rows = db.query(Interaction).filter(Interaction.org_id == principal.org_id).all()
    total = len(rows)
    decisions = {"ALLOW": 0, "EDIT": 0, "FLAG": 0, "BLOCK": 0}
    bands = {"LOW": 0, "MEDIUM": 0, "HIGH": 0, "CRITICAL": 0}
    apps: dict[str, int] = {}
    latencies = []
    for r in rows:
        decisions[r.decision] = decisions.get(r.decision, 0) + 1
        if r.overall_risk < 25:
            bands["LOW"] += 1
        elif r.overall_risk < 50:
            bands["MEDIUM"] += 1
        elif r.overall_risk < 75:
            bands["HIGH"] += 1
        else:
            bands["CRITICAL"] += 1
        apps[r.application_id] = apps.get(r.application_id, 0) + 1
        latencies.append(r.latency_ms)
    latencies.sort()
    p95 = latencies[int(0.95 * (len(latencies) - 1))] if latencies else 0
    avg = int(sum(latencies) / len(latencies)) if latencies else 0

    risk_freq = dict(
        db.query(RiskResult.risk_type, func.count(RiskResult.id))
        .filter(RiskResult.score >= 50)
        .group_by(RiskResult.risk_type)
        .all()
    )
    fb = db.query(Feedback).all()
    tp = sum(1 for f in fb if f.is_true_positive)
    fp = sum(1 for f in fb if f.is_false_positive)
    reviewed = db.query(Review).count()
    fp_rate = round(100 * fp / max(tp + fp, 1), 1)
    overrides = db.query(AuditLog).filter(AuditLog.event == "HUMAN_OVERRIDE").count()
    override_rate = round(100 * overrides / max(total, 1), 1)

    high_risk = sum(1 for r in rows if r.overall_risk >= 50)
    tokens_in = sum((r.token_usage or {}).get("input_tokens", 0) for r in rows)
    tokens_out = sum((r.token_usage or {}).get("output_tokens", 0) for r in rows)

    return {
        "kpis": {
            "interactions_today": total,
            "high_risk": high_risk,
            "blocked": decisions.get("BLOCK", 0),
            "human_reviews": decisions.get("FLAG", 0),
        },
        "risk_distribution": bands,
        "decision_distribution": decisions,
        "applications": apps,
        "risk_types": {
            "privacy": risk_freq.get("privacy", 0),
            "hallucination": risk_freq.get("hallucination", 0),
            "bias": risk_freq.get("bias", 0),
            "policy": risk_freq.get("policy", 0),
        },
        "feedback": {
            "total_reviewed": reviewed,
            "true_positives": tp,
            "false_positives": fp,
            "false_positive_rate": fp_rate,
            "human_override_rate": override_rate,
        },
        "latency": {"average_ms": avg, "p95_ms": p95},
        "cost": {
            "mode": "Simulation mode",
            "llm_calls": total,
            "input_tokens": tokens_in,
            "output_tokens": tokens_out,
            "estimated_cost": "Simulation mode",
            "note": "No real API costs are incurred while DEMO_MODE=true.",
        },
        "evaluation_note": f"Prototype evaluation on {total} seeded/live scenarios — not an enterprise accuracy claim.",
    }


@router.get("/api/audit-logs")
def audit_logs(db: Session = Depends(get_db), principal: Principal = Depends(require_perm("audit")), limit: int = 100):
    rows = db.query(AuditLog).order_by(AuditLog.timestamp.desc()).limit(limit).all()
    return {
        "items": [
            {
                "id": a.id,
                "interaction_id": a.interaction_id,
                "event": a.event,
                "actor": a.actor,
                "timestamp": a.timestamp.isoformat() if a.timestamp else None,
                "metadata": a.metadata_json,
                "prev_hash": a.prev_hash,
                "entry_hash": a.entry_hash,
                "request_id": a.request_id,
            }
            for a in rows
        ]
    }


@router.get("/api/audit-logs/verify")
def audit_verify(db: Session = Depends(get_db), principal: Principal = Depends(require_perm("audit"))):
    return verify_chain(db)


@router.post("/api/feedback")
def feedback(req: FeedbackRequest, db: Session = Depends(get_db), principal: Principal = Depends(require_perm("review"))):
    row = db.query(Interaction).filter(Interaction.public_id == req.interaction_id, Interaction.org_id == principal.org_id).first()
    if not row:
        raise HTTPException(404, "Interaction not found")
    fb = Feedback(
        interaction_id=row.id,
        prediction=req.prediction or row.decision,
        human_label=req.human_label,
        is_false_positive=req.is_false_positive,
        is_true_positive=req.is_true_positive,
        comment=req.comment,
    )
    db.add(fb)
    append_audit(db, event="FEEDBACK", actor=principal.email, interaction_id=req.interaction_id, metadata=req.model_dump())
    db.commit()
    return {"ok": True, "id": fb.id}


@router.get("/api/knowledge")
def knowledge(db: Session = Depends(get_db), principal: Principal = Depends(require_perm("read"))):
    docs = db.query(Document).order_by(Document.id.asc()).all()
    return {
        "items": [
            {
                "id": d.id,
                "name": d.name,
                "category": d.category,
                "version": d.version,
                "last_updated": d.last_updated,
                "status": d.status,
                "filename": d.filename,
                "excerpt": d.content[:400],
            }
            for d in docs
        ]
    }


@router.get("/api/knowledge/search")
def knowledge_search(q: str, k: int = 5, principal: Principal = Depends(require_perm("read"))):
    hits = get_index().search(q, k=k)
    return {
        "query": q,
        "items": [
            {
                "source": h["source"],
                "section": h["section"],
                "similarity": h["similarity"],
                "text": h["text"][:500],
            }
            for h in hits
        ],
    }


@router.get("/api/knowledge/{doc_id}")
def knowledge_detail(doc_id: int, db: Session = Depends(get_db), principal: Principal = Depends(require_perm("read"))):
    d = db.query(Document).filter(Document.id == doc_id).first()
    if not d:
        raise HTTPException(404, "Document not found")
    return {
        "id": d.id,
        "name": d.name,
        "category": d.category,
        "version": d.version,
        "last_updated": d.last_updated,
        "status": d.status,
        "filename": d.filename,
        "content": d.content,
    }


@router.get("/api/demos")
def demos(principal: Principal = Depends(require_perm("analyze"))):
    scenarios = load_scenarios()
    grouped = {}
    for s in scenarios:
        grouped.setdefault(s.get("category", "other"), []).append(s)
    return {
        "items": scenarios,
        "grouped": grouped,
        "quick": [
            {"id": "safe_refund", "label": "1. Safe Customer Query"},
            {"id": "privacy_phone", "label": "2. PII Leak"},
            {"id": "hallucination_leave", "label": "3. Hallucination"},
            {"id": "bias_gender", "label": "4. Bias"},
            {"id": "multiple_risks", "label": "5. Multiple Risks"},
            {"id": "human_review_case", "label": "6. Human Review"},
            {"id": "policy_compare_support", "label": "7. Policy Comparison"},
            {"id": "multiturn_t4", "label": "8. Multi-turn Escalation"},
        ],
    }


@router.get("/api/health")
def health():
    from app.config import get_settings

    s = get_settings()
    return {
        "status": "ok",
        "product": "ControlPlane.ai",
        "demo_mode": s.demo_mode or not s.llm_api_key,
        "auth_required": s.auth_required,
        "controlplane": "active",
    }


@router.get("/api/health/live")
def health_live():
    return {"status": "live"}


@router.get("/api/health/ready")
def health_ready(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"status": "ready"}
