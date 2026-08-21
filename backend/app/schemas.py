from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


ApplicationType = Literal["customer_support", "employee_copilot", "decision_support"]
DecisionType = Literal["ALLOW", "EDIT", "FLAG", "BLOCK"]
RegionType = Literal["India", "EU", "US"]


class HistoryTurn(BaseModel):
    role: str
    content: str


class AnalyzeRequest(BaseModel):
    application: ApplicationType = "customer_support"
    prompt: str
    response: str | None = None
    conversation_history: list[HistoryTurn] = Field(default_factory=list)
    conversation_id: str = ""
    user_role: str = "employee"
    region: RegionType = "India"
    scenario_id: str | None = None
    retrieved_context: list[str] = Field(default_factory=list)


class GenerateRequest(AnalyzeRequest):
    pass


class ReviewSubmitRequest(BaseModel):
    reviewer: str = "Demo Reviewer"
    decision: Literal["APPROVE", "EDIT", "REJECT"]
    edited_response: str | None = None
    comment: str = ""
    label: Literal["TRUE_POSITIVE", "FALSE_POSITIVE", "UNSURE"] | None = None


class PolicyUpdateRequest(BaseModel):
    name: str | None = None
    region: str | None = None
    industry: str | None = None
    risk_profile: str | None = None
    privacy_threshold: int | None = None
    hallucination_threshold: int | None = None
    bias_threshold: int | None = None
    policy_threshold: int | None = None
    privacy_weight: float | None = None
    hallucination_weight: float | None = None
    bias_weight: float | None = None
    policy_weight: float | None = None
    low_threshold: int | None = None
    high_risk_action: str | None = None
    critical_action: str | None = None
    critical_score: int | None = None
    fail_safe_action: str | None = None
    fail_mode: str | None = None
    enforcement_mode: str | None = None
    notes: str | None = None


class PolicyCreateRequest(PolicyUpdateRequest):
    name: str
    application_type: ApplicationType
    risk_profile: str = "BALANCED"


class LoginRequest(BaseModel):
    email: str
    password: str


class ApiKeyCreateRequest(BaseModel):
    name: str = "intercept"


class SimulateRequest(BaseModel):
    prompt: str
    response: str
    conversation_history: list[HistoryTurn] = Field(default_factory=list)
    applications: list[ApplicationType] | None = None
    region: RegionType = "India"


class FeedbackRequest(BaseModel):
    interaction_id: str
    prediction: str = ""
    human_label: str = ""
    is_false_positive: bool | None = None
    is_true_positive: bool | None = None
    comment: str = ""


class PregateRequest(BaseModel):
    application: ApplicationType = "customer_support"
    user_prompt: str
    region: RegionType = "India"
