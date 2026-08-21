"use client";

import { createContext, useContext, useEffect, useState } from "react";
import { usePathname, useRouter } from "next/navigation";

export type AuthUser = {
  email: string;
  name: string;
  role: string;
  org_id: number;
  permissions: string[];
};

const Ctx = createContext<{ user: AuthUser | null; refresh: () => Promise<boolean>; logout: () => Promise<void> }>({
  user: null,
  refresh: async () => false,
  logout: async () => undefined,
});

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const [user, setUser] = useState<AuthUser | null>(null);
  const [ready, setReady] = useState(false);

  async function refresh() {
    const res = await fetch("/api/auth/me", { credentials: "include", cache: "no-store" });
    if (res.ok) {
      setUser(await res.json());
      return true;
    }
    setUser(null);
    return false;
  }

  async function logout() {
    await fetch("/api/auth/logout", { method: "POST", credentials: "include" });
    setUser(null);
    router.push("/login");
  }

  useEffect(() => {
    if (pathname === "/login") {
      setReady(true);
      return;
    }
    refresh().then((ok) => {
      setReady(true);
      if (!ok) router.replace("/login");
    });
  }, [pathname, router]);

  if (pathname === "/login") {
    return <Ctx.Provider value={{ user, refresh, logout }}>{children}</Ctx.Provider>;
  }
  if (!ready) {
    return <div className="min-h-screen grid place-items-center text-sm text-slate-500">Checking session…</div>;
  }
  return <Ctx.Provider value={{ user, refresh, logout }}>{children}</Ctx.Provider>;
}

export function useAuth() {
  return useContext(Ctx);
}
