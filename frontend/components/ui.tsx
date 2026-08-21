import { cn, decisionStyle, riskColor, severityStyle } from "@/lib/utils";
import { Decision } from "@/lib/types";

export function Card({
  children,
  className,
}: {
  children: React.ReactNode;
  className?: string;
}) {
  return <div className={cn("bg-white border border-slate-200 rounded-xl shadow-card", className)}>{children}</div>;
}

export function DecisionBadge({ decision }: { decision: string }) {
  return (
    <span className={cn("inline-flex items-center px-2 py-0.5 rounded border text-xs font-semibold", decisionStyle(decision as Decision))}>
      {decision}
    </span>
  );
}

export function SeverityBadge({ severity }: { severity: string }) {
  return (
    <span className={cn("inline-flex px-2 py-0.5 rounded text-[11px] font-medium", severityStyle(severity))}>
      {severity}
    </span>
  );
}

export function RiskMeter({ score, label }: { score: number; label: string }) {
  return (
    <div>
      <div className="flex justify-between text-xs mb-1">
        <span className="text-slate-600">{label}</span>
        <span className="font-semibold" style={{ color: riskColor(score) }}>
          {score}
        </span>
      </div>
      <div className="h-1.5 rounded-full bg-slate-100 overflow-hidden">
        <div className="h-full rounded-full" style={{ width: `${Math.min(score, 100)}%`, background: riskColor(score) }} />
      </div>
    </div>
  );
}

export function Kpi({ label, value, hint }: { label: string; value: string | number; hint?: string }) {
  return (
    <Card className="p-4">
      <div className="text-xs uppercase tracking-wide text-slate-500">{label}</div>
      <div className="mt-1 text-2xl font-semibold text-slate-900">{value}</div>
      {hint ? <div className="text-xs text-slate-400 mt-1">{hint}</div> : null}
    </Card>
  );
}
