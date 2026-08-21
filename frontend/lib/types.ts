export type ApplicationId = "customer_support" | "employee_copilot" | "decision_support";
export type Decision = "ALLOW" | "EDIT" | "FLAG" | "BLOCK";

export type RiskBlock = {
  score: number;
  confidence: number;
  severity: string;
  status?: string;
  reasons?: string[];
  evidence?: Evidence[];
  latency_ms?: number;
  extra?: Record<string, unknown>;
};

export type Evidence = {
  source?: string;
  section?: string;
  match?: string | Record<string, unknown>;
  similarity?: number;
};

export type Policy = {
  id: number;
  name: string;
  application_type: string;
  region: string;
  industry: string;
  risk_profile: string;
  privacy_threshold: number;
  hallucination_threshold: number;
  bias_threshold: number;
  policy_threshold: number;
  privacy_weight: number;
  hallucination_weight: number;
  bias_weight: number;
  policy_weight: number;
  low_threshold: number;
  high_risk_action: string;
  critical_action: string;
  critical_score: number;
  fail_safe_action: string;
  fail_mode?: string;
  enforcement_mode?: string;
  version?: number;
  notes: string;
  assumption?: string;
};

export type Interaction = {
  id?: number;
  interaction_id: string;
  application: string;
  prompt?: string;
  user_prompt?: string;
  ai_response: string;
  edited_response?: string | null;
  final_user_output: string;
  conversation_history?: { role: string; content: string }[];
  region?: string;
  timestamp?: string;
  overall_risk: number;
  overall_severity?: string;
  decision: Decision | string;
  policy?: Policy | null;
  latency_ms?: number;
  latency?: Record<string, number>;
  reasons?: string[];
  evidence?: Evidence[];
  explanation?: string;
  abstained?: boolean;
  review_status?: string;
  risks?: Record<string, RiskBlock>;
  pre_gate?: Record<string, unknown>;
  timeline?: { step: string; detail: string }[];
  reviews?: { reviewer: string; decision: string; comment: string; timestamp?: string }[];
  audit_logs?: { event: string; actor: string; timestamp?: string; metadata?: unknown }[];
  token_usage?: Record<string, unknown>;
  demo_mode?: boolean;
};

export type Analytics = {
  kpis: {
    interactions_today: number;
    high_risk: number;
    blocked: number;
    human_reviews: number;
  };
  risk_distribution: Record<string, number>;
  decision_distribution: Record<string, number>;
  applications: Record<string, number>;
  risk_types: Record<string, number>;
  feedback: {
    total_reviewed: number;
    true_positives: number;
    false_positives: number;
    false_positive_rate: number;
    human_override_rate: number;
  };
  latency: { average_ms: number; p95_ms: number };
  cost: Record<string, unknown>;
  evaluation_note: string;
};
