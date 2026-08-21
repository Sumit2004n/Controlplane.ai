"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { api, Demo } from "@/lib/api";
import { Card } from "@/components/ui";
import { useAppState } from "@/lib/state";
import { ApplicationId } from "@/lib/types";

const QUICK = [
  { id: "safe_refund", label: "1. Safe Customer Query" },
  { id: "privacy_phone", label: "2. PII Leak" },
  { id: "hallucination_leave", label: "3. Hallucination" },
  { id: "bias_gender", label: "4. Bias" },
  { id: "multiple_risks", label: "5. Multiple Risks" },
  { id: "human_review_case", label: "6. Human Review" },
  { id: "policy_compare_support", label: "7. Policy Comparison" },
  { id: "multiturn_t4", label: "8. Multi-turn Escalation" },
];

export default function DemoPage() {
  const router = useRouter();
  const { setApplication } = useAppState();
  const [items, setItems] = useState<Demo[]>([]);
  const [running, setRunning] = useState<string | null>(null);

  useEffect(() => {
    api.demos().then((d) => setItems(d.items));
  }, []);

  async function run(id: string) {
    const demo = items.find((d) => d.id === id);
    if (!demo) return;
    setRunning(id);
    setApplication(demo.application as ApplicationId);
    const result = await api.analyze({
      application: demo.application,
      prompt: demo.prompt,
      response: demo.ai_response,
      conversation_history: demo.conversation_history || [],
      scenario_id: demo.id,
    });
    setRunning(null);
    if (id === "policy_compare_support") {
      router.push("/simulator");
      return;
    }
    if (id === "human_review_case") {
      router.push("/reviews");
      return;
    }
    router.push(`/interactions/${result.interaction_id}`);
  }

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-xl font-semibold">Demo mode</h1>
        <p className="text-sm text-slate-500">
          Preconfigured scenarios for a 5–7 minute judging walkthrough. No external API key required.
        </p>
      </div>
      <div className="grid grid-cols-2 gap-3">
        {QUICK.map((q) => (
          <Card key={q.id} className="p-4">
            <div className="flex items-center justify-between">
              <div className="text-sm font-medium">{q.label}</div>
              <button
                onClick={() => run(q.id)}
                className="text-xs bg-ink-900 text-white rounded-md px-3 py-1.5"
                disabled={running === q.id}
              >
                {running === q.id ? "Running…" : "Run"}
              </button>
            </div>
          </Card>
        ))}
      </div>
      <Card className="p-5 text-sm space-y-2">
        <div className="font-medium">Suggested 7-minute flow</div>
        <ol className="list-decimal pl-5 space-y-1 text-slate-700">
          <li>Dashboard — different applications, different risk tolerance.</li>
          <li>Safe refund query → ALLOW.</li>
          <li>45-day leave hallucination → contradicted by HR Policy.</li>
          <li>Rahul phone number → BLOCK.</li>
          <li>Gender-based hiring → FLAG / human review.</li>
          <li>Policy simulator — same output, different decision.</li>
          <li>Review queue override → audit log.</li>
        </ol>
      </Card>
    </div>
  );
}
