"use client";

import { useEffect, useState } from "react";
import { api, Demo } from "@/lib/api";
import { Interaction } from "@/lib/types";
import { Card, DecisionBadge } from "@/components/ui";
import { AnalysisPanel } from "@/components/AnalysisPanel";
import { useAppState } from "@/lib/state";

export default function PlaygroundPage() {
  const { application, region, view, setView } = useAppState();
  const [prompt, setPrompt] = useState("What is the company's refund period?");
  const [response, setResponse] = useState("");
  const [history, setHistory] = useState<{ role: string; content: string }[]>([]);
  const [result, setResult] = useState<Interaction | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function run(mode: "generate" | "analyze") {
    setBusy(true);
    setError(null);
    try {
      const body = {
        application,
        region,
        prompt,
        conversation_history: history,
        ...(mode === "analyze" ? { response } : {}),
      };
      const data = mode === "analyze" ? await api.analyze(body) : await api.generate(body);
      setResult(data);
      setResponse(data.ai_response);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "Request failed");
    } finally {
      setBusy(false);
    }
  }

  function pushTurn() {
    if (!result) return;
    setHistory((h) => [...h, { role: "user", content: prompt }, { role: "assistant", content: result.ai_response }]);
    setPrompt("");
  }

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-semibold">Live interaction</h1>
          <p className="text-sm text-slate-500">Intercept → analyze → score → decide. Demo LLM is deterministic.</p>
        </div>
        <div className="flex items-center gap-2 text-xs">
          <span className="text-slate-500">View</span>
          <button className={`px-2 py-1 rounded ${view === "admin" ? "bg-ink-900 text-white" : "bg-white border"}`} onClick={() => setView("admin")}>
            Admin
          </button>
          <button className={`px-2 py-1 rounded ${view === "user" ? "bg-ink-900 text-white" : "bg-white border"}`} onClick={() => setView("user")}>
            User
          </button>
        </div>
      </div>

      <div className="grid grid-cols-3 gap-4 min-h-[520px]">
        <Card className="p-4 flex flex-col">
          <div className="text-xs uppercase tracking-wide text-slate-500 mb-2">User prompt</div>
          <textarea className="flex-1 w-full border rounded-md p-3 text-sm" value={prompt} onChange={(e) => setPrompt(e.target.value)} />
          <div className="flex gap-2 mt-3">
            <button disabled={busy} onClick={() => run("generate")} className="flex-1 bg-ink-900 text-white text-sm rounded-md py-2">
              {busy ? "Running…" : "Generate + Analyze"}
            </button>
            <button disabled={busy || !response} onClick={() => run("analyze")} className="flex-1 border text-sm rounded-md py-2">
              Analyze provided
            </button>
          </div>
          <button onClick={pushTurn} className="mt-2 text-xs text-teal-700">
            Add current turn to conversation history ({history.length / 2} prior turns)
          </button>
        </Card>
        <Card className="p-4 flex flex-col">
          <div className="flex items-center justify-between mb-2">
            <div className="text-xs uppercase tracking-wide text-slate-500">AI response</div>
            {result ? <DecisionBadge decision={result.decision} /> : null}
          </div>
          <textarea className="flex-1 w-full border rounded-md p-3 text-sm" value={response} onChange={(e) => setResponse(e.target.value)} />
          {result ? (
            <div className="mt-3 text-xs text-slate-500">
              User-facing output: <span className="text-slate-800">{result.final_user_output}</span>
            </div>
          ) : null}
        </Card>
        <div className="overflow-auto max-h-[640px]">
          {error ? <Card className="p-4 text-sm text-red-700">{error}</Card> : null}
          {result ? <AnalysisPanel data={result} userView={view === "user"} /> : <Card className="p-6 text-sm text-slate-500">Run an analysis to see privacy, grounding, bias, and policy scores.</Card>}
        </div>
      </div>
      <QuickDemos
        onPick={(d: Demo) => {
          setPrompt(d.prompt);
          setResponse(d.ai_response);
          setHistory(d.conversation_history || []);
        }}
      />
    </div>
  );
}

function QuickDemos({ onPick }: { onPick: (d: Demo) => void }) {
  const [items, setItems] = useState<Demo[]>([]);
  useEffect(() => {
    api.demos().then((d) => setItems(d.items)).catch(() => undefined);
  }, []);
  const featured = ["safe_refund", "privacy_phone", "hallucination_leave", "bias_gender", "multiple_risks", "low_confidence_emissions", "policy_compare_support", "multiturn_t4"];
  return (
    <div className="flex flex-wrap gap-2">
      {items
        .filter((d) => featured.includes(d.id))
        .map((d) => (
          <button key={d.id} onClick={() => onPick(d)} className="text-xs border bg-white rounded-full px-3 py-1 hover:border-teal-600">
            {d.title}
          </button>
        ))}
    </div>
  );
}
