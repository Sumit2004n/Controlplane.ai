"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { api } from "@/lib/api";
import { Interaction } from "@/lib/types";
import { Card, DecisionBadge } from "@/components/ui";
import { appLabel, timeAgo } from "@/lib/utils";

export default function InteractionsPage() {
  const [items, setItems] = useState<Interaction[]>([]);
  const [q, setQ] = useState("");

  useEffect(() => {
    api.interactions({ limit: "80", q }).then((r) => setItems(r.items)).catch(() => undefined);
  }, [q]);

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-semibold">Interactions</h1>
          <p className="text-sm text-slate-500">Every analyzed AI response with decision and audit trail.</p>
        </div>
        <input
          className="border rounded-md text-sm px-3 py-1.5 w-64"
          placeholder="Search prompt or ID"
          value={q}
          onChange={(e) => setQ(e.target.value)}
        />
      </div>
      <Card>
        <table className="w-full text-sm">
          <thead className="text-xs text-slate-500 bg-slate-50">
            <tr>
              <th className="text-left px-4 py-2 font-medium">ID</th>
              <th className="text-left px-4 py-2 font-medium">Application</th>
              <th className="text-left px-4 py-2 font-medium">Risk</th>
              <th className="text-left px-4 py-2 font-medium">Decision</th>
              <th className="text-left px-4 py-2 font-medium">When</th>
              <th className="text-left px-4 py-2 font-medium">Prompt</th>
            </tr>
          </thead>
          <tbody>
            {items.map((row) => (
              <tr key={row.interaction_id} className="border-t">
                <td className="px-4 py-2">
                  <Link className="text-teal-700" href={`/interactions/${row.interaction_id}`}>
                    {row.interaction_id}
                  </Link>
                </td>
                <td className="px-4 py-2">{appLabel(row.application)}</td>
                <td className="px-4 py-2">{row.overall_risk}</td>
                <td className="px-4 py-2">
                  <DecisionBadge decision={row.decision} />
                </td>
                <td className="px-4 py-2 text-slate-500">{timeAgo(row.timestamp)}</td>
                <td className="px-4 py-2 truncate max-w-lg text-slate-600">{row.prompt || row.user_prompt}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </Card>
    </div>
  );
}
