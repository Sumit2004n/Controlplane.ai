import { Interaction, Policy, Analytics } from "./types";

async function req<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(path, {
    ...init,
    credentials: "include",
    headers: { "Content-Type": "application/json", ...(init?.headers || {}) },
    cache: "no-store",
  });
  if (res.status === 401 && typeof window !== "undefined" && !window.location.pathname.startsWith("/login")) {
    window.location.href = "/login";
  }
  if (!res.ok) {
    const text = await res.text();
    throw new Error(text || res.statusText);
  }
  return res.json() as Promise<T>;
}

export const api = {
  health: () => req<{ demo_mode: boolean; controlplane: string }>("/api/health"),
  analytics: () => req<Analytics>("/api/analytics"),
  interactions: (params?: Record<string, string>) => {
    const q = new URLSearchParams(params);
    return req<{ items: Interaction[]; count: number }>(`/api/interactions?${q}`);
  },
  interaction: (id: string) => req<Interaction>(`/api/interactions/${id}`),
  analyze: (body: object) => req<Interaction>("/api/interactions/analyze", { method: "POST", body: JSON.stringify(body) }),
  generate: (body: object) =>
    req<Interaction>("/api/interactions/generate-and-analyze", { method: "POST", body: JSON.stringify(body) }),
  reviews: (status = "pending") => req<{ items: Interaction[]; count: number }>(`/api/reviews?status=${status}`),
  submitReview: (id: string, body: object) =>
    req<Interaction>(`/api/reviews/${id}`, { method: "POST", body: JSON.stringify(body) }),
  policies: () => req<{ items: Policy[] }>("/api/policies"),
  updatePolicy: (id: number, body: object) =>
    req<Policy>(`/api/policies/${id}`, { method: "PUT", body: JSON.stringify(body) }),
  simulate: (body: object) => req<{ insight: string; results: Interaction[] }>("/api/policies/simulate", { method: "POST", body: JSON.stringify(body) }),
  audit: () => req<{ items: { id: number; interaction_id: string; event: string; actor: string; timestamp: string; metadata: unknown }[] }>("/api/audit-logs"),
  knowledge: () => req<{ items: { id: number; name: string; category: string; version: string; last_updated: string; status: string; excerpt: string }[] }>("/api/knowledge"),
  knowledgeDoc: (id: number) => req<{ id: number; name: string; content: string; category: string; version: string; last_updated: string; status: string }>("/api/knowledge/" + id),
  demos: () => req<{ items: Demo[]; quick: { id: string; label: string }[] }>("/api/demos"),
  feedback: (body: object) => req("/api/feedback", { method: "POST", body: JSON.stringify(body) }),
};

export type Demo = {
  id: string;
  title: string;
  category: string;
  application: string;
  prompt: string;
  ai_response: string;
  conversation_history?: { role: string; content: string }[];
  notes?: string;
};
