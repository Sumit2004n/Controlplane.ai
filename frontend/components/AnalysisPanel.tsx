"use client";

import { Card, DecisionBadge, RiskMeter, SeverityBadge } from "./ui";
import { Interaction } from "@/lib/types";
import { appLabel } from "@/lib/utils";

export function AnalysisPanel({ data, userView = false }: { data: Interaction; userView?: boolean }) {
  if (userView) {
    return (
      <Card className="p-5 space-y-3">
        <div className="text-xs uppercase tracking-wide text-slate-500">User view</div>
        <DecisionBadge decision={data.decision} />
        <p className="text-sm text-slate-800 whitespace-pre-wrap">{data.final_user_output}</p>
        <p className="text-xs text-slate-400">Internal risk scores are hidden in the end-user view.</p>
      </Card>
    );
  }

  const risks = data.risks || {};
  return (
    <div className="space-y-4">
      <Card className="p-5">
        <div className="flex items-start justify-between gap-3">
          <div>
            <div className="text-xs text-slate-500">Overall risk</div>
            <div className="text-3xl font-semibold">{data.overall_risk}</div>
            <div className="text-xs text-slate-500 mt-1">
              {data.overall_severity || ""} · {appLabel(data.application)} · {data.policy?.risk_profile}
            </div>
          </div>
          <DecisionBadge decision={data.decision} />
        </div>
        <div className="grid grid-cols-2 gap-3 mt-4">
          {["privacy", "hallucination", "bias", "policy"].map((k) => (
            <RiskMeter key={k} label={k} score={risks[k]?.score ?? 0} />
          ))}
        </div>
        {data.abstained ? (
          <div className="mt-3 text-xs bg-orange-50 text-orange-800 border border-orange-200 rounded-md px-3 py-2">
            Abstention: evidence was insufficient. Routed to human review rather than asserting a fact.
          </div>
        ) : null}
      </Card>

      <Card className="p-5 space-y-3">
        <div className="text-sm font-semibold">Why?</div>
        {Object.entries(risks).map(([k, v]) => (
          <div key={k} className="border-b border-slate-100 pb-2 last:border-0">
            <div className="flex items-center justify-between text-sm">
              <span className="capitalize font-medium">{k}</span>
              <span className="flex items-center gap-2">
                <SeverityBadge severity={v.severity} />
                <span className="text-xs text-slate-500">{v.score} · conf {Math.round((v.confidence || 0) * 100)}%</span>
              </span>
            </div>
            <ul className="mt-1 text-xs text-slate-600 list-disc pl-4">
              {(v.reasons || []).slice(0, 2).map((r) => (
                <li key={r}>{r}</li>
              ))}
            </ul>
          </div>
        ))}
      </Card>

      <Card className="p-5">
        <div className="text-sm font-semibold mb-2">Evidence</div>
        {(data.evidence || []).length === 0 ? (
          <p className="text-xs text-slate-500">No retrieved evidence for this interaction.</p>
        ) : (
          <div className="space-y-2">
            {(data.evidence || []).slice(0, 6).map((e, i) => (
              <div key={i} className="text-xs bg-slate-50 rounded-md p-2">
                <div className="font-medium text-slate-700">
                  {e.source} {e.section ? `— ${e.section}` : ""}
                </div>
                <div className="text-slate-600 mt-1 whitespace-pre-wrap">
                  {typeof e.match === "string" ? e.match : JSON.stringify(e.match)}
                </div>
              </div>
            ))}
          </div>
        )}
      </Card>

      <Card className="p-5">
        <div className="text-sm font-semibold mb-2">Explanation</div>
        <pre className="text-xs text-slate-700 whitespace-pre-wrap font-sans leading-relaxed">{data.explanation}</pre>
      </Card>
    </div>
  );
}
