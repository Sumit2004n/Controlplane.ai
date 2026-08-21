"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/lib/auth";

const ACCOUNTS = [
  { role: "Governance manager", email: "admin@meridian.example", password: "ChangeMe!Admin" },
  { role: "App owner", email: "owner@meridian.example", password: "ChangeMe!Owner" },
  { role: "Reviewer", email: "reviewer@meridian.example", password: "ChangeMe!Review" },
  { role: "Auditor", email: "auditor@meridian.example", password: "ChangeMe!Audit" },
];

export default function LoginPage() {
  const router = useRouter();
  const { refresh } = useAuth();
  const [email, setEmail] = useState("admin@meridian.example");
  const [password, setPassword] = useState("ChangeMe!Admin");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError("");
    const res = await fetch("/api/auth/login", {
      method: "POST",
      credentials: "include",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email, password }),
    });
    setBusy(false);
    if (!res.ok) {
      setError("Invalid email or password");
      return;
    }
    await refresh();
    router.push("/");
  }

  return (
    <div className="min-h-screen bg-ink-900 text-white grid place-items-center p-6">
      <div className="w-full max-w-md">
        <div className="text-sm text-teal-300 mb-2">ControlPlane.ai</div>
        <h1 className="text-2xl font-semibold">Sign in</h1>
        <p className="text-sm text-slate-400 mt-1">Role-based access to the governance control plane. Seeded demo accounts only.</p>
        <form onSubmit={submit} className="mt-6 space-y-3">
          <input className="w-full rounded-md px-3 py-2 text-slate-900" value={email} onChange={(e) => setEmail(e.target.value)} />
          <input className="w-full rounded-md px-3 py-2 text-slate-900" type="password" value={password} onChange={(e) => setPassword(e.target.value)} />
          {error ? <div className="text-sm text-red-300">{error}</div> : null}
          <button disabled={busy} className="w-full bg-teal-500 text-ink-900 font-semibold rounded-md py-2">
            {busy ? "Signing in…" : "Sign in"}
          </button>
        </form>
        <div className="mt-6 text-xs text-slate-400 space-y-1">
          {ACCOUNTS.map((a) => (
            <button
              key={a.email}
              type="button"
              className="block w-full text-left hover:text-white"
              onClick={() => {
                setEmail(a.email);
                setPassword(a.password);
              }}
            >
              {a.role}: {a.email}
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}
