"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { api } from "@/lib/api";
import { Interaction } from "@/lib/types";
import { Card, DecisionBadge } from "@/components/ui";
import { AnalysisPanel } from "@/components/AnalysisPanel";
import { appLabel } from "@/lib/utils";

export default function InteractionDetailPage() {
  const params = useParams<{ id: string }>();
  const [data, setData] = useState<Interaction | null>(null);

  useEffect(() => {
    if (params.id) api.interaction(params.id).then(setData).catch(() => undefined);
  }, [params.id]);

  if (!data) return <div className="text-sm text-slate-500">Loading interaction…</div>;

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <div className="text-xs text-slate-500">{data.interaction_id}</div>
          <h1 className="text-xl font-semibold">{appLabel(data.application)}</h1>
        </div>
        <DecisionBadge decision={data.decision} />
      </div>
      <div className="grid grid-cols-3 gap-4">
        <Card className="p-4 col-span-2 space-y-4">
          <div>
            <div className="text-xs uppercase text-slate-500">User prompt</div>
            <p className="text-sm mt-1 whitespace-pre-wrap">{data.prompt || data.user_prompt}</p>
          </div>
          <div>
            <div className="text-xs uppercase text-slate-500">AI response</div>
            <p className="text-sm mt-1 whitespace-pre-wrap">{data.ai_response}</p>
          </div>
          <div>
            <div className="text-xs uppercase text-slate-500">User-facing output</div>
            <p className="text-sm mt-1 whitespace-pre-wrap">{data.final_user_output}</p>
          </div>
          <div>
            <div className="text-xs uppercase text-slate-500 mb-2">Timeline</div>
            <ol className="text-sm space-y-1">
              {(data.timeline || []).map((t, i) => (
                <li key={i} className="flex gap-2">
                  <span className="text-slate-400">{i + 1}.</span>
                  <span className="font-medium">{t.step}</span>
                  <span className="text-slate-500">— {t.detail}</span>
                </li>
              ))}
            </ol>
          </div>
          {data.latency ? (
            <div className="grid grid-cols-3 gap-2 text-xs">
              {Object.entries(data.latency).map(([k, v]) => (
                <div key={k} className="bg-slate-50 rounded p-2">
                  <div className="text-slate-500">{k}</div>
                  <div className="font-semibold">{v} ms</div>
                </div>
              ))}
            </div>
          ) : null}
        </Card>
        <AnalysisPanel data={data} />
      </div>
    </div>
  );
}
