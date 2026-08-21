"use client";

import { Card } from "@/components/ui";

export default function SettingsPage() {
  return (
    <div className="space-y-4 max-w-3xl">
      <h1 className="text-xl font-semibold">Settings & limitations</h1>
      <Card className="p-5 space-y-3 text-sm text-slate-700">
        <p>ControlPlane.ai is a Round 2 prototype for the Accenture Innovation Challenge 2026.</p>
        <ul className="list-disc pl-5 space-y-1">
          <li>Simulated enterprise data is used. There is no production customer information in this repository.</li>
          <li>Risk scores are prototype estimates, not calibrated probabilities.</li>
          <li>Bias detection is heuristic. It cannot perfectly determine real-world discrimination. Wording in the product is “potential bias detected.”</li>
          <li>Hallucination verification depends on the documents in the sample knowledge base.</li>
          <li>Regional profiles (India / EU / US) demonstrate configurable governance. They are not GDPR, DPDP, HIPAA, or CCPA compliance engines.</li>
          <li>Production deployment would require enterprise IAM, SSO, network controls, and a formally reviewed model-risk process.</li>
          <li>Human oversight remains necessary for high-impact decisions.</li>
        </ul>
      </Card>
      <Card className="p-5 space-y-2 text-sm">
        <div className="font-medium">Environment</div>
        <p>DEMO_MODE defaults to true. LLM_API_KEY is never sent to the browser. All model calls are server-side.</p>
        <p>Fail-safe: if a critical detector errors under a strict policy, ControlPlane flags for human review instead of silently allowing.</p>
      </Card>
    </div>
  );
}
