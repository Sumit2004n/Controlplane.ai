"use client";

import { Card } from "@/components/ui";

export default function SettingsPage() {
  return (
    <div className="space-y-4 max-w-3xl">
      <h1 className="text-xl font-semibold">Settings & limitations</h1>
      <Card className="p-5 space-y-3 text-sm text-slate-700">
        <p>
          This build adds a <strong>production foundation</strong> on top of the Round 2 prototype: login, RBAC, org tenancy,
          policy versions, at-rest encryption of prompts/responses, and a hash-chained audit log.
        </p>
        <p>It is still not a certified enterprise platform. It does not implement SSO, SOC 2, GDPR/DPDP/HIPAA engines, or multi-region failover.</p>
        <ul className="list-disc pl-5 space-y-1">
          <li>Simulated enterprise data only.</li>
          <li>Risk scores remain prototype estimates.</li>
          <li>Bias detection is heuristic, not a legal finding.</li>
          <li>Regional profiles are configurable policy, not legal compliance.</li>
          <li>Change SECRET_KEY before any real deployment. The default key is for local/demo only.</li>
          <li>Human oversight remains necessary for high-impact decisions.</li>
        </ul>
      </Card>
      <Card className="p-5 space-y-2 text-sm">
        <div className="font-medium">Intercept authentication</div>
        <p>
          Calling applications should send <code className="mono">X-API-Key</code> (seeded demo key{" "}
          <code className="mono">cpk_demo_meridian_controlplane</code>) or a session cookie. Governance managers can mint new keys.
        </p>
        <p>Shadow mode records ALLOW/EDIT/FLAG/BLOCK without enforcing it on the user-facing output — use it before turning on blocks.</p>
      </Card>
    </div>
  );
}
