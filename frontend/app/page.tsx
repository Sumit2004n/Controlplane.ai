"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { Bar, BarChart, CartesianGrid, Cell, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api } from "@/lib/api";
import { Analytics, Interaction } from "@/lib/types";
import { Card, DecisionBadge, Kpi } from "@/components/ui";
import { appLabel, timeAgo } from "@/lib/utils";

const PIE_COLORS = ["#059669", "#d97706", "#ea580c", "#dc2626"];

export default function DashboardPage() {
  const [analytics, setAnalytics] = useState<Analytics | null>(null);
  const [recent, setRecent] = useState<Interaction[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([api.analytics(), api.interactions({ limit: "8" })])
      .then(([a, i]) => {
        setAnalytics(a);
        setRecent(i.items);
      })
      .catch((e) => setError(String(e.message || e)));
  }, []);

  if (error) {
    return (
      <Card className="p-6 text-sm text-red-700">
        Backend unavailable. Start the API on port 8000. {error}
      </Card>
    );
  }
  if (!analytics) return <div className="text-sm text-slate-500">Loading governance snapshot…</div>;

  const riskData = Object.entries(analytics.risk_distribution).map(([name, value]) => ({ name, value }));
  const decisionData = Object.entries(analytics.decision_distribution).map(([name, value]) => ({ name, value }));
  const typeData = Object.entries(analytics.risk_types).map(([name, value]) => ({ name, value }));

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-semibold text-slate-900">Governance dashboard</h1>
        <p className="text-sm text-slate-500 mt-1">
          Policy-aware control layer across Customer Support, Employee Copilot, and Decision Support.
        </p>
      </div>
      <div className="grid grid-cols-4 gap-4">
        <Kpi label="Interactions today" value={analytics.kpis.interactions_today} hint="Seeded + live prototype events" />
        <Kpi label="High risk" value={analytics.kpis.high_risk} />
        <Kpi label="Blocked" value={analytics.kpis.blocked} />
        <Kpi label="Human reviews" value={analytics.kpis.human_reviews} />
      </div>
      <div className="grid grid-cols-3 gap-4">
        <Card className="p-4">
          <div className="text-sm font-medium mb-3">Risk distribution</div>
          <div className="h-52">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie data={riskData} dataKey="value" nameKey="name" innerRadius={48} outerRadius={72}>
                  {riskData.map((_, i) => (
                    <Cell key={i} fill={PIE_COLORS[i % PIE_COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </Card>
        <Card className="p-4">
          <div className="text-sm font-medium mb-3">Decision distribution</div>
          <div className="h-52">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={decisionData}>
                <CartesianGrid strokeDasharray="3 3" vertical={false} />
                <XAxis dataKey="name" fontSize={11} />
                <YAxis fontSize={11} />
                <Tooltip />
                <Bar dataKey="value" fill="#0f766e" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>
        <Card className="p-4">
          <div className="text-sm font-medium mb-3">Risk types (score ≥ 50)</div>
          <div className="h-52">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={typeData} layout="vertical">
                <CartesianGrid strokeDasharray="3 3" horizontal={false} />
                <XAxis type="number" fontSize={11} />
                <YAxis type="category" dataKey="name" fontSize={11} width={90} />
                <Tooltip />
                <Bar dataKey="value" fill="#334155" radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>
      </div>
      <Card>
        <div className="px-4 py-3 border-b flex items-center justify-between">
          <div className="text-sm font-medium">Recent incidents</div>
          <Link href="/interactions" className="text-xs text-teal-700">
            View all
          </Link>
        </div>
        <table className="w-full text-sm">
          <thead className="text-xs text-slate-500 bg-slate-50">
            <tr>
              <th className="text-left font-medium px-4 py-2">Time</th>
              <th className="text-left font-medium px-4 py-2">Application</th>
              <th className="text-left font-medium px-4 py-2">Risk</th>
              <th className="text-left font-medium px-4 py-2">Decision</th>
              <th className="text-left font-medium px-4 py-2">Prompt</th>
            </tr>
          </thead>
          <tbody>
            {recent.map((row) => (
              <tr key={row.interaction_id} className="border-t">
                <td className="px-4 py-2 text-slate-500">{timeAgo(row.timestamp)}</td>
                <td className="px-4 py-2">{appLabel(row.application)}</td>
                <td className="px-4 py-2 font-medium">{row.overall_risk}</td>
                <td className="px-4 py-2">
                  <DecisionBadge decision={row.decision} />
                </td>
                <td className="px-4 py-2 text-slate-600 truncate max-w-md">{row.prompt || row.user_prompt}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </Card>
      <p className="text-xs text-slate-400">{analytics.evaluation_note}</p>
    </div>
  );
}
