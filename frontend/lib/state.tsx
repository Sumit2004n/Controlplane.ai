"use client";

import { createContext, useContext, useMemo, useState } from "react";
import { ApplicationId } from "./types";

type Ctx = {
  application: ApplicationId;
  setApplication: (v: ApplicationId) => void;
  region: "India" | "EU" | "US";
  setRegion: (v: "India" | "EU" | "US") => void;
  view: "admin" | "user";
  setView: (v: "admin" | "user") => void;
};

const C = createContext<Ctx | null>(null);

export function AppStateProvider({ children }: { children: React.ReactNode }) {
  const [application, setApplication] = useState<ApplicationId>("employee_copilot");
  const [region, setRegion] = useState<"India" | "EU" | "US">("India");
  const [view, setView] = useState<"admin" | "user">("admin");
  const value = useMemo(
    () => ({ application, setApplication, region, setRegion, view, setView }),
    [application, region, view]
  );
  return <C.Provider value={value}>{children}</C.Provider>;
}

export function useAppState() {
  const ctx = useContext(C);
  if (!ctx) throw new Error("AppState missing");
  return ctx;
}
