from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import JSON

from app.database.session import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Policy(Base):
    __tablename__ = "policies"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    application_type: Mapped[str] = mapped_column(String(64), nullable=False)
    region: Mapped[str] = mapped_column(String(32), default="India")
    industry: Mapped[str] = mapped_column(String(64), default="Financial Services")
    risk_profile: Mapped[str] = mapped_column(String(32), default="BALANCED")
    privacy_threshold: Mapped[int] = mapped_column(Integer, default=70)
    hallucination_threshold: Mapped[int] = mapped_column(Integer, default=75)
    bias_threshold: Mapped[int] = mapped_column(Integer, default=70)
    policy_threshold: Mapped[int] = mapped_column(Integer, default=70)
    privacy_weight: Mapped[float] = mapped_column(Float, default=0.30)
    hallucination_weight: Mapped[float] = mapped_column(Float, default=0.30)
    bias_weight: Mapped[float] = mapped_column(Float, default=0.20)
    policy_weight: Mapped[float] = mapped_column(Float, default=0.20)
    low_threshold: Mapped[int] = mapped_column(Integer, default=25)
    high_risk_action: Mapped[str] = mapped_column(String(32), default="FLAG")
    critical_action: Mapped[str] = mapped_column(String(32), default="BLOCK")
    critical_score: Mapped[int] = mapped_column(Integer, default=85)
    fail_safe_action: Mapped[str] = mapped_column(String(32), default="FLAG")
    notes: Mapped[str] = mapped_column(Text, default="")


class Document(Base):
    __tablename__ = "documents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    category: Mapped[str] = mapped_column(String(64), nullable=False)
    version: Mapped[str] = mapped_column(String(32), default="1.0")
    last_updated: Mapped[str] = mapped_column(String(32), default="")
    status: Mapped[str] = mapped_column(String(32), default="Active")
    filename: Mapped[str] = mapped_column(String(200), nullable=False)
    content: Mapped[str] = mapped_column(Text, default="")


class Interaction(Base):
    __tablename__ = "interactions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    public_id: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    application_id: Mapped[str] = mapped_column(String(64), index=True)
    user_prompt: Mapped[str] = mapped_column(Text, default="")
    ai_response: Mapped[str] = mapped_column(Text, default="")
    edited_response: Mapped[str | None] = mapped_column(Text, nullable=True)
    final_user_output: Mapped[str] = mapped_column(Text, default="")
    conversation_id: Mapped[str] = mapped_column(String(64), default="")
    conversation_history: Mapped[list] = mapped_column(JSON, default=list)
    user_role: Mapped[str] = mapped_column(String(64), default="employee")
    region: Mapped[str] = mapped_column(String(32), default="India")
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
    overall_risk: Mapped[int] = mapped_column(Integer, default=0)
    decision: Mapped[str] = mapped_column(String(32), index=True)
    policy_id: Mapped[int | None] = mapped_column(ForeignKey("policies.id"), nullable=True)
    latency_ms: Mapped[int] = mapped_column(Integer, default=0)
    latency_breakdown: Mapped[dict] = mapped_column(JSON, default=dict)
    reasons: Mapped[list] = mapped_column(JSON, default=list)
    evidence: Mapped[list] = mapped_column(JSON, default=list)
    pre_gate: Mapped[dict] = mapped_column(JSON, default=dict)
    explanation: Mapped[str] = mapped_column(Text, default="")
    abstained: Mapped[bool] = mapped_column(Boolean, default=False)
    review_status: Mapped[str] = mapped_column(String(32), default="none")
    scenario_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    token_usage: Mapped[dict] = mapped_column(JSON, default=dict)

    policy: Mapped["Policy"] = relationship()
    risk_results: Mapped[list["RiskResult"]] = relationship(back_populates="interaction", cascade="all, delete-orphan")
    reviews: Mapped[list["Review"]] = relationship(back_populates="interaction", cascade="all, delete-orphan")


class RiskResult(Base):
    __tablename__ = "risk_results"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    interaction_id: Mapped[int] = mapped_column(ForeignKey("interactions.id"), index=True)
    risk_type: Mapped[str] = mapped_column(String(32), index=True)
    score: Mapped[int] = mapped_column(Integer, default=0)
    confidence: Mapped[float] = mapped_column(Float, default=0.0)
    severity: Mapped[str] = mapped_column(String(16), default="LOW")
    status: Mapped[str] = mapped_column(String(32), default="")
    reasons: Mapped[list] = mapped_column(JSON, default=list)
    evidence: Mapped[list] = mapped_column(JSON, default=list)
    latency_ms: Mapped[int] = mapped_column(Integer, default=0)

    interaction: Mapped["Interaction"] = relationship(back_populates="risk_results")


class Review(Base):
    __tablename__ = "reviews"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    interaction_id: Mapped[int] = mapped_column(ForeignKey("interactions.id"), index=True)
    reviewer: Mapped[str] = mapped_column(String(120), default="Demo Reviewer")
    decision: Mapped[str] = mapped_column(String(32), default="")
    edited_response: Mapped[str | None] = mapped_column(Text, nullable=True)
    comment: Mapped[str] = mapped_column(Text, default="")
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    interaction: Mapped["Interaction"] = relationship(back_populates="reviews")


class Feedback(Base):
    __tablename__ = "feedback"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    interaction_id: Mapped[int] = mapped_column(ForeignKey("interactions.id"), index=True)
    prediction: Mapped[str] = mapped_column(String(32), default="")
    human_label: Mapped[str] = mapped_column(String(32), default="")
    is_false_positive: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    is_true_positive: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    comment: Mapped[str] = mapped_column(Text, default="")
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    interaction_id: Mapped[str] = mapped_column(String(32), index=True, default="")
    event: Mapped[str] = mapped_column(String(64), index=True)
    actor: Mapped[str] = mapped_column(String(120), default="system")
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
    metadata_json: Mapped[dict] = mapped_column("metadata", JSON, default=dict)
