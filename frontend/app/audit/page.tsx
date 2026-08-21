"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { Card } from "@/components/ui";
import { timeAgo } from "@/lib/utils";

type Log = {
  id: number;
  interaction_id: string;
  event: string;
  actor: string;
  timestamp: string;
  metadata: unknown;
};

export default function AuditPage() {
  const [items, setItems] = useState<Log[]>([]);
  useEffect(() => {
    api.audit().then((r) => setItems(r.items));
  }, []);

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-xl font-semibold">Audit logs</h1>
        <p className="text-sm text-slate-500">Every ControlPlane decision, policy change, and human override is recorded.</p>
      </div>
      <Card>
        <table className="w-full text-sm">
          <thead className="text-xs bg-slate-50 text-slate-500">
            <tr>
              <th className="text-left px-4 py-2">Time</th>
              <th className="text-left px-4 py-2">Event</th>
              <th className="text-left px-4 py-2">Actor</th>
              <th className="text-left px-4 py-2">Interaction</th>
              <th className="text-left px-4 py-2">Metadata</th>
            </tr>
          </thead>
          <tbody>
            {items.map((row) => (
              <tr key={row.id} className="border-t align-top">
                <td className="px-4 py-2 text-slate-500 whitespace-nowrap">{timeAgo(row.timestamp)}</td>
                <td className="px-4 py-2 font-medium">{row.event}</td>
                <td className="px-4 py-2">{row.actor}</td>
                <td className="px-4 py-2 mono text-xs">{row.interaction_id || "—"}</td>
                <td className="px-4 py-2 text-xs text-slate-600">
                  <pre className="whitespace-pre-wrap font-sans">{JSON.stringify(row.metadata, null, 2)}</pre>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </Card>
    </div>
  );
}
