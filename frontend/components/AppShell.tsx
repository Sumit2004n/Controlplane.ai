"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  Activity,
  BookOpen,
  ClipboardList,
  Gauge,
  LayoutDashboard,
  ListTodo,
  Scale,
  ScrollText,
  Settings,
  Shield,
  Sparkles,
} from "lucide-react";
import { cn, appLabel } from "./../lib/utils";
import { useAppState } from "./../lib/state";
import { useAuth } from "@/lib/auth";

const NAV = [
  { href: "/", label: "Dashboard", icon: LayoutDashboard, perm: "read" },
  { href: "/playground", label: "Live Interaction", icon: Sparkles, perm: "analyze" },
  { href: "/live", label: "Live Monitor", icon: Activity, perm: "read" },
  { href: "/interactions", label: "Interactions", icon: ClipboardList, perm: "read" },
  { href: "/reviews", label: "Review Queue", icon: ListTodo, perm: "review" },
  { href: "/policies", label: "Policies", icon: Scale, perm: "policy" },
  { href: "/simulator", label: "Policy Simulator", icon: Shield, perm: "analyze" },
  { href: "/knowledge", label: "Knowledge Base", icon: BookOpen, perm: "read" },
  { href: "/analytics", label: "Analytics", icon: Gauge, perm: "read" },
  { href: "/audit", label: "Audit Logs", icon: ScrollText, perm: "audit" },
  { href: "/settings", label: "Settings", icon: Settings, perm: "read" },
];

export function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const { application, setApplication, region, setRegion } = useAppState();
  const { user, logout } = useAuth();

  if (pathname === "/login") {
    return <>{children}</>;
  }

  const nav = NAV.filter((item) => !user || user.permissions?.includes(item.perm) || user.role === "governance_manager");

  return (
    <div className="flex min-h-screen">
      <aside className="w-[240px] shrink-0 bg-ink-900 text-slate-200 flex flex-col">
        <div className="px-5 py-5 border-b border-white/10">
          <div className="flex items-center gap-2">
            <div className="h-8 w-8 rounded-lg bg-teal-500/20 text-teal-300 grid place-items-center font-semibold">CP</div>
            <div>
              <div className="text-sm font-semibold tracking-tight text-white">ControlPlane.ai</div>
              <div className="text-[11px] text-slate-400">Enterprise AI Governance</div>
            </div>
          </div>
        </div>
        <nav className="flex-1 px-3 py-4 space-y-0.5">
          {nav.map((item) => {
            const active = pathname === item.href || (item.href !== "/" && pathname.startsWith(item.href));
            const Icon = item.icon;
            return (
              <Link
                key={item.href}
                href={item.href}
                className={cn(
                  "flex items-center gap-2.5 rounded-md px-3 py-2 text-[13px] transition-colors",
                  active ? "bg-white/10 text-white" : "text-slate-400 hover:text-white hover:bg-white/5"
                )}
              >
                <Icon size={16} />
                {item.label}
              </Link>
            );
          })}
        </nav>
        <div className="px-4 py-4 border-t border-white/10 text-[11px] text-slate-500">
          {user ? (
            <div>
              <div className="text-slate-300">{user.name || user.email}</div>
              <div className="capitalize">{user.role.replaceAll("_", " ")}</div>
              <button onClick={() => logout()} className="mt-2 text-teal-300">
                Sign out
              </button>
            </div>
          ) : (
            "Sign in required"
          )}
        </div>
      </aside>
      <div className="flex-1 min-w-0 flex flex-col">
        <header className="h-14 bg-white border-b border-slate-200 px-6 flex items-center justify-between">
          <div className="flex items-center gap-4">
            <div className="flex items-center gap-2 text-xs">
              <span className="h-2 w-2 rounded-full bg-emerald-500" />
              <span className="font-medium text-slate-700">ControlPlane Active</span>
              <span className="text-slate-400">Authenticated</span>
            </div>
            <Link href="/demo" className="text-xs font-semibold uppercase tracking-wide bg-ink-900 text-white px-3 py-1.5 rounded-md">
              Demo Mode
            </Link>
          </div>
          <div className="flex items-center gap-3 text-sm">
            <label className="text-xs text-slate-500">Application</label>
            <select
              className="border border-slate-200 rounded-md text-sm px-2 py-1.5 bg-white"
              value={application}
              onChange={(e) => setApplication(e.target.value as typeof application)}
            >
              <option value="customer_support">Customer Support</option>
              <option value="employee_copilot">Employee Copilot</option>
              <option value="decision_support">Decision Support</option>
            </select>
            <label className="text-xs text-slate-500">Region</label>
            <select
              className="border border-slate-200 rounded-md text-sm px-2 py-1.5 bg-white"
              value={region}
              onChange={(e) => setRegion(e.target.value as typeof region)}
            >
              <option>India</option>
              <option>EU</option>
              <option>US</option>
            </select>
            <div className="text-xs text-slate-500 pl-2 border-l">{appLabel(application)}</div>
          </div>
        </header>
        <main className="flex-1 p-6">{children}</main>
      </div>
    </div>
  );
}
