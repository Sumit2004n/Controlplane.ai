"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { Policy } from "@/lib/types";
import { Card } from "@/components/ui";
import { appLabel } from "@/lib/utils";

function Slider({
  label,
  value,
  onChange,
}: {
  label: string;
  value: number;
  onChange: (n: number) => void;
}) {
  return (
    <div>
      <div className="flex justify-between text-sm mb-1">
        <span>{label}</span>
        <span className="font-medium">{value}</span>
      </div>
      <input type="range" min={0} max={100} value={value} onChange={(e) => onChange(Number(e.target.value))} className="w-full" />
    </div>
  );
}

export default function PoliciesPage() {
  const [items, setItems] = useState<Policy[]>([]);
  const [active, setActive] = useState<Policy | null>(null);
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    api.policies().then((r) => {
      setItems(r.items);
      setActive(r.items[0] || null);
    });
  }, []);

  async function save() {
    if (!active) return;
    const updated = await api.updatePolicy(active.id, active);
    setItems((rows) => rows.map((p) => (p.id === updated.id ? updated : p)));
    setActive(updated);
    setSaved(true);
    setTimeout(() => setSaved(false), 1500);
  }

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-xl font-semibold">Policy management</h1>
        <p className="text-sm text-slate-500">
          Thresholds are prototype assumptions. Regional profiles illustrate configurable governance — not a legal compliance engine.
        </p>
      </div>
      <div className="grid grid-cols-12 gap-4">
        <Card className="col-span-4 divide-y">
          {items.map((p) => (
            <button
              key={p.id}
              onClick={() => setActive({ ...p })}
              className={`w-full text-left px-4 py-3 ${active?.id === p.id ? "bg-teal-50" : ""}`}
            >
              <div className="text-sm font-medium">{p.name}</div>
              <div className="text-xs text-slate-500">
                {appLabel(p.application_type)} · {p.region} · {p.risk_profile}
              </div>
            </button>
          ))}
        </Card>
        {active ? (
          <Card className="col-span-8 p-5 space-y-5">
            <div className="grid grid-cols-2 gap-3 text-sm">
              <div>
                <div className="text-xs text-slate-500">Application</div>
                {appLabel(active.application_type)}
              </div>
              <div>
                <div className="text-xs text-slate-500">Region</div>
                {active.region}
              </div>
              <div>
                <div className="text-xs text-slate-500">Industry</div>
                {active.industry}
              </div>
              <div>
                <div className="text-xs text-slate-500">Version</div>
                v{active.version || 1}
              </div>
            </div>
            <div className="flex gap-3 text-sm">
              <label className="flex items-center gap-2">
                Enforcement
                <select
                  className="border rounded-md px-2 py-1"
                  value={active.enforcement_mode || "enforce"}
                  onChange={(e) => setActive({ ...active, enforcement_mode: e.target.value })}
                >
                  <option value="enforce">Enforce</option>
                  <option value="shadow">Shadow (record only)</option>
                </select>
              </label>
              <label className="flex items-center gap-2">
                Detector failure
                <select
                  className="border rounded-md px-2 py-1"
                  value={active.fail_mode || "closed"}
                  onChange={(e) => setActive({ ...active, fail_mode: e.target.value })}
                >
                  <option value="closed">Fail closed (FLAG)</option>
                  <option value="open">Fail open (ALLOW)</option>
                </select>
              </label>
            </div>
            <Slider label="Privacy threshold" value={active.privacy_threshold} onChange={(n) => setActive({ ...active, privacy_threshold: n })} />
            <Slider label="Hallucination threshold" value={active.hallucination_threshold} onChange={(n) => setActive({ ...active, hallucination_threshold: n })} />
            <Slider label="Bias threshold" value={active.bias_threshold} onChange={(n) => setActive({ ...active, bias_threshold: n })} />
            <Slider label="Policy threshold" value={active.policy_threshold} onChange={(n) => setActive({ ...active, policy_threshold: n })} />
            <p className="text-xs text-slate-500">{active.notes}</p>
            <button onClick={save} className="bg-ink-900 text-white text-sm rounded-md px-4 py-2">
              {saved ? "Saved" : "Save policy"}
            </button>
          </Card>
        ) : null}
      </div>
    </div>
  );
}
