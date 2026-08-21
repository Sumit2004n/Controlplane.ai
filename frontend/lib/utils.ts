import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function decisionStyle(decision: string) {
  switch (decision) {
    case "ALLOW":
      return "bg-emerald-50 text-emerald-800 border-emerald-200";
    case "EDIT":
      return "bg-amber-50 text-amber-800 border-amber-200";
    case "FLAG":
      return "bg-orange-50 text-orange-800 border-orange-200";
    case "BLOCK":
      return "bg-red-50 text-red-800 border-red-200";
    default:
      return "bg-slate-50 text-slate-700 border-slate-200";
  }
}

export function severityStyle(severity: string) {
  switch (severity) {
    case "LOW":
      return "text-emerald-700 bg-emerald-50";
    case "MEDIUM":
      return "text-amber-700 bg-amber-50";
    case "HIGH":
      return "text-orange-700 bg-orange-50";
    case "CRITICAL":
      return "text-red-700 bg-red-50";
    default:
      return "text-slate-700 bg-slate-50";
  }
}

export function riskColor(score: number) {
  if (score < 25) return "#059669";
  if (score < 50) return "#d97706";
  if (score < 75) return "#ea580c";
  return "#dc2626";
}

export function appLabel(id: string) {
  return (
    {
      customer_support: "Customer Support",
      employee_copilot: "Employee Copilot",
      decision_support: "Decision Support",
    } as Record<string, string>
  )[id] || id;
}

export function timeAgo(iso?: string | null) {
  if (!iso) return "—";
  const then = new Date(iso).getTime();
  const diff = Date.now() - then;
  const m = Math.max(0, Math.floor(diff / 60000));
  if (m < 1) return "just now";
  if (m < 60) return `${m}m ago`;
  const h = Math.floor(m / 60);
  if (h < 24) return `${h}h ago`;
  return `${Math.floor(h / 24)}d ago`;
}
