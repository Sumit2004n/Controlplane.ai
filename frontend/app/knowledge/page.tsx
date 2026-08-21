"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { Card } from "@/components/ui";

type Doc = {
  id: number;
  name: string;
  category: string;
  version: string;
  last_updated: string;
  status: string;
  excerpt: string;
};

export default function KnowledgePage() {
  const [items, setItems] = useState<Doc[]>([]);
  const [active, setActive] = useState<{ name: string; content: string; version: string; last_updated: string; status: string; category: string } | null>(null);

  useEffect(() => {
    api.knowledge().then((r) => setItems(r.items));
  }, []);

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-xl font-semibold">Knowledge base</h1>
        <p className="text-sm text-slate-500">Simulated enterprise documents used for grounding / hallucination checks.</p>
      </div>
      <div className="grid grid-cols-12 gap-4">
        <div className="col-span-5 space-y-2">
          {items.map((d) => (
            <Card key={d.id} className="p-4 cursor-pointer hover:border-teal-600" >
              <button className="text-left w-full" onClick={() => api.knowledgeDoc(d.id).then(setActive)}>
                <div className="flex items-center justify-between">
                  <div className="text-sm font-medium">{d.name}</div>
                  <span className="text-[11px] text-emerald-700">{d.status}</span>
                </div>
                <div className="text-xs text-slate-500 mt-1">
                  {d.category} · v{d.version} · {d.last_updated}
                </div>
              </button>
            </Card>
          ))}
        </div>
        <Card className="col-span-7 p-5 overflow-auto max-h-[70vh]">
          {active ? (
            <>
              <div className="text-sm font-semibold mb-1">{active.name}</div>
              <div className="text-xs text-slate-500 mb-4">
                {active.category} · {active.version} · {active.last_updated} · {active.status}
              </div>
              <pre className="whitespace-pre-wrap text-sm font-sans text-slate-700">{active.content}</pre>
            </>
          ) : (
            <p className="text-sm text-slate-500">Select a document to inspect the source used by the grounding engine.</p>
          )}
        </Card>
      </div>
    </div>
  );
}
