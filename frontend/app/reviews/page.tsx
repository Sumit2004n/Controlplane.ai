"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { Interaction } from "@/lib/types";
import { Card, DecisionBadge } from "@/components/ui";
import { AnalysisPanel } from "@/components/AnalysisPanel";
import { appLabel, timeAgo } from "@/lib/utils";

export default function ReviewsPage() {
  const [items, setItems] = useState<Interaction[]>([]);
  const [active, setActive] = useState<Interaction | null>(null);
  const [comment, setComment] = useState("");
  const [edited, setEdited] = useState("");
  const [label, setLabel] = useState<"TRUE_POSITIVE" | "FALSE_POSITIVE" | "UNSURE">("TRUE_POSITIVE");

  function load() {
    api.reviews("all").then((r) => {
      setItems(r.items);
      setActive((cur) => cur || r.items[0] || null);
    });
  }

  useEffect(() => {
    load();
  }, []);

  useEffect(() => {
    if (active) setEdited(active.ai_response);
  }, [active]);

  async function submit(decision: "APPROVE" | "EDIT" | "REJECT") {
    if (!active) return;
    await api.submitReview(active.interaction_id, {
      reviewer: "Demo Reviewer",
      decision,
      edited_response: decision === "EDIT" ? edited : null,
      comment,
      label,
    });
    setComment("");
    load();
  }

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-xl font-semibold">Review queue</h1>
        <p className="text-sm text-slate-500">Human-in-the-loop for FLAG decisions. Overrides are written to the audit log.</p>
      </div>
      <div className="grid grid-cols-12 gap-4">
        <Card className="col-span-4 overflow-hidden">
          <table className="w-full text-sm">
            <thead className="text-xs bg-slate-50 text-slate-500">
              <tr>
                <th className="text-left px-3 py-2">ID</th>
                <th className="text-left px-3 py-2">Risk</th>
                <th className="text-left px-3 py-2">Status</th>
              </tr>
            </thead>
            <tbody>
              {items.map((row) => (
                <tr
                  key={row.interaction_id}
                  className={`border-t cursor-pointer ${active?.interaction_id === row.interaction_id ? "bg-teal-50" : ""}`}
                  onClick={() => setActive(row)}
                >
                  <td className="px-3 py-2">
                    <div className="font-medium">{row.interaction_id}</div>
                    <div className="text-[11px] text-slate-500">{appLabel(row.application)}</div>
                  </td>
                  <td className="px-3 py-2">{row.overall_risk}</td>
                  <td className="px-3 py-2 text-xs">{row.review_status}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
        <div className="col-span-8 space-y-3">
          {active ? (
            <>
              <Card className="p-4 space-y-2">
                <div className="flex items-center justify-between">
                  <div>
                    <div className="text-xs text-slate-500">{active.interaction_id} · {timeAgo(active.timestamp)}</div>
                    <div className="font-medium">{appLabel(active.application)}</div>
                  </div>
                  <DecisionBadge decision={active.decision} />
                </div>
                <div className="text-xs uppercase text-slate-500">Prompt</div>
                <p className="text-sm">{active.prompt || active.user_prompt}</p>
                <div className="text-xs uppercase text-slate-500">AI response</div>
                <p className="text-sm whitespace-pre-wrap">{active.ai_response}</p>
              </Card>
              <div className="grid grid-cols-2 gap-3">
                <AnalysisPanel data={active} />
                <Card className="p-4 space-y-3">
                  <div className="text-sm font-semibold">Reviewer action</div>
                  <textarea className="w-full border rounded-md p-2 text-sm min-h-24" placeholder="Reviewer comment" value={comment} onChange={(e) => setComment(e.target.value)} />
                  <textarea className="w-full border rounded-md p-2 text-sm min-h-24" value={edited} onChange={(e) => setEdited(e.target.value)} />
                  <select className="border rounded-md text-sm px-2 py-1.5 w-full" value={label} onChange={(e) => setLabel(e.target.value as typeof label)}>
                    <option value="TRUE_POSITIVE">True positive — confirm risk</option>
                    <option value="FALSE_POSITIVE">False positive — detection incorrect</option>
                    <option value="UNSURE">Unsure</option>
                  </select>
                  <div className="flex gap-2">
                    <button onClick={() => submit("APPROVE")} className="flex-1 bg-emerald-700 text-white rounded-md py-2 text-sm">
                      Approve
                    </button>
                    <button onClick={() => submit("EDIT")} className="flex-1 bg-amber-600 text-white rounded-md py-2 text-sm">
                      Edit
                    </button>
                    <button onClick={() => submit("REJECT")} className="flex-1 bg-red-700 text-white rounded-md py-2 text-sm">
                      Reject
                    </button>
                  </div>
                </Card>
              </div>
            </>
          ) : (
            <Card className="p-8 text-sm text-slate-500">No flagged interactions in the queue.</Card>
          )}
        </div>
      </div>
    </div>
  );
}
