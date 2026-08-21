"use client";

import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { api } from "@/lib/api";
import { Interaction } from "@/lib/types";
import { Card, DecisionBadge } from "@/components/ui";
import { appLabel, timeAgo } from "@/lib/utils";

export default function LivePage() {
  const [items, setItems] = useState<Interaction[]>([]);
  const [application, setApplication] = useState("");
  const [decision, setDecision] = useState("");

  useEffect(() => {
    const load = () =>
      api.interactions({ limit: "40" }).then((r) => setItems(r.items)).catch(() => undefined);
    load();
    const id = setInterval(load, 4000);
    return () => clearInterval(id);
  }, []);

  const filtered = useMemo(
    () =>
      items.filter((i) => (!application || i.application === application) && (!decision || i.decision === decision)),
    [items, application, decision]
  );

  return (
    <div className="space-y-4">
      <div className="flex items-end justify-between">
        <div>
          <h1 className="text-xl font-semibold">Live monitor</h1>
          <p className="text-sm text-slate-500">Streaming the latest ControlPlane decisions (4s refresh).</p>
        </div>
        <div className="flex gap-2">
          <select className="border rounded-md text-sm px-2 py-1.5" value={application} onChange={(e) => setApplication(e.target.value)}>
            <option value="">All applications</option>
            <option value="customer_support">Customer Support</option>
            <option value="employee_copilot">Employee Copilot</option>
            <option value="decision_support">Decision Support</option>
          </select>
          <select className="border rounded-md text-sm px-2 py-1.5" value={decision} onChange={(e) => setDecision(e.target.value)}>
            <option value="">All decisions</option>
            <option>ALLOW</option>
            <option>EDIT</option>
            <option>FLAG</option>
            <option>BLOCK</option>
          </select>
        </div>
      </div>
      <Card>
        <table className="w-full text-sm">
          <thead className="text-xs text-slate-500 bg-slate-50">
            <tr>
              <th className="text-left px-4 py-2 font-medium">Time</th>
              <th className="text-left px-4 py-2 font-medium">Application</th>
              <th className="text-left px-4 py-2 font-medium">Risk</th>
              <th className="text-left px-4 py-2 font-medium">Decision</th>
              <th className="text-left px-4 py-2 font-medium">Policy</th>
              <th className="text-left px-4 py-2 font-medium">ID</th>
            </tr>
          </thead>
          <tbody>
            {filtered.map((row) => (
              <tr key={row.interaction_id} className="border-t hover:bg-slate-50">
                <td className="px-4 py-2 mono text-xs">{timeAgo(row.timestamp)}</td>
                <td className="px-4 py-2">{appLabel(row.application)}</td>
                <td className="px-4 py-2 font-semibold">{row.overall_risk}</td>
                <td className="px-4 py-2">
                  <DecisionBadge decision={row.decision} />
                </td>
                <td className="px-4 py-2 text-slate-500">{row.policy?.risk_profile}</td>
                <td className="px-4 py-2">
                  <Link className="text-teal-700 text-xs" href={`/interactions/${row.interaction_id}`}>
                    {row.interaction_id}
                  </Link>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </Card>
    </div>
  );
}
