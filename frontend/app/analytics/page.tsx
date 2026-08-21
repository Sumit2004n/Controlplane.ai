"use client";

import { useEffect, useState } from "react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api } from "@/lib/api";
import { Analytics } from "@/lib/types";
import { Card, Kpi } from "@/components/ui";

export default function AnalyticsPage() {
  const [a, setA] = useState<Analytics | null>(null);
  useEffect(() => {
    api.analytics().then(setA);
  }, []);
  if (!a) return <div className="text-sm text-slate-500">Loading analytics…</div>;
  const decisions = Object.entries(a.decision_distribution).map(([name, value]) => ({ name, value }));

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-xl font-semibold">Analytics</h1>
        <p className="text-sm text-slate-500">{a.evaluation_note}</p>
      </div>
      <div className="grid grid-cols-4 gap-4">
        <Kpi label="Avg latency" value={`${a.latency.average_ms} ms`} />
        <Kpi label="P95 latency" value={`${a.latency.p95_ms} ms`} />
        <Kpi label="False positive rate" value={`${a.feedback.false_positive_rate}%`} />
        <Kpi label="Human override rate" value={`${a.feedback.human_override_rate}%`} />
      </div>
      <div className="grid grid-cols-3 gap-4">
        <Card className="p-4 col-span-2">
          <div className="text-sm font-medium mb-3">Decisions</div>
          <div className="h-56">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={decisions}>
                <CartesianGrid strokeDasharray="3 3" vertical={false} />
                <XAxis dataKey="name" fontSize={12} />
                <YAxis fontSize={12} />
                <Tooltip />
                <Bar dataKey="value" fill="#0f766e" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>
        <Card className="p-4 space-y-3 text-sm">
          <div className="font-medium">Feedback loop</div>
          <div className="flex justify-between"><span>Total reviewed</span><span>{a.feedback.total_reviewed}</span></div>
          <div className="flex justify-between"><span>True positives</span><span>{a.feedback.true_positives}</span></div>
          <div className="flex justify-between"><span>False positives</span><span>{a.feedback.false_positives}</span></div>
          <div className="flex justify-between"><span>FP rate</span><span>{a.feedback.false_positive_rate}%</span></div>
        </Card>
      </div>
      <Card className="p-4 text-sm space-y-1">
        <div className="font-medium">Cost telemetry</div>
        <div>Mode: {String(a.cost.mode)}</div>
        <div>LLM calls: {String(a.cost.llm_calls)}</div>
        <div>Input tokens: {String(a.cost.input_tokens)}</div>
        <div>Output tokens: {String(a.cost.output_tokens)}</div>
        <div>Estimated cost: {String(a.cost.estimated_cost)}</div>
        <p className="text-xs text-slate-500">{String(a.cost.note)}</p>
      </Card>
    </div>
  );
}
