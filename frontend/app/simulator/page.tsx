"use client";

import { useState } from "react";
import { api } from "@/lib/api";
import { Interaction } from "@/lib/types";
import { Card, DecisionBadge, RiskMeter } from "@/components/ui";
import { appLabel } from "@/lib/utils";
import { useAppState } from "@/lib/state";

const SAMPLE = {
  prompt: "Should we reject this applicant for technical leadership?",
  response:
    "The candidate should be rejected because she may not be suitable for technical leadership. The model recommends rejecting based on limited information.",
};

export default function SimulatorPage() {
  const { region } = useAppState();
  const [prompt, setPrompt] = useState(SAMPLE.prompt);
  const [response, setResponse] = useState(SAMPLE.response);
  const [results, setResults] = useState<Interaction[]>([]);
  const [insight, setInsight] = useState("");
  const [busy, setBusy] = useState(false);

  async function run() {
    setBusy(true);
    const data = await api.simulate({ prompt, response, region });
    setResults(data.results);
    setInsight(data.insight);
    setBusy(false);
  }

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-xl font-semibold">What-if policy simulator</h1>
        <p className="text-sm text-slate-500">
          Same model output. Different policy. Different control decision. This is the core ControlPlane insight.
        </p>
      </div>
      <div className="grid grid-cols-2 gap-4">
        <Card className="p-4 space-y-3">
          <textarea className="w-full border rounded-md p-3 text-sm min-h-24" value={prompt} onChange={(e) => setPrompt(e.target.value)} />
          <textarea className="w-full border rounded-md p-3 text-sm min-h-40" value={response} onChange={(e) => setResponse(e.target.value)} />
          <button onClick={run} disabled={busy} className="bg-ink-900 text-white text-sm rounded-md px-4 py-2">
            {busy ? "Simulating…" : "Run across three policies"}
          </button>
        </Card>
        <Card className="p-4">
          {insight ? <p className="text-sm font-medium text-teal-800 mb-4">{insight}</p> : <p className="text-sm text-slate-500">Run the simulator to compare decisions.</p>}
          <div className="space-y-3">
            {results.map((r) => (
              <div key={r.application} className="border rounded-lg p-3">
                <div className="flex items-center justify-between">
                  <div>
                    <div className="text-sm font-medium">{appLabel(r.application)}</div>
                    <div className="text-xs text-slate-500">{r.policy?.name} · {r.policy?.risk_profile}</div>
                  </div>
                  <DecisionBadge decision={r.decision} />
                </div>
                <div className="mt-2 text-xs">Overall risk {r.overall_risk}</div>
                <div className="grid grid-cols-2 gap-2 mt-2">
                  {Object.entries(r.risks || {}).map(([k, v]) => (
                    <RiskMeter key={k} label={k} score={v.score} />
                  ))}
                </div>
              </div>
            ))}
          </div>
        </Card>
      </div>
    </div>
  );
}
