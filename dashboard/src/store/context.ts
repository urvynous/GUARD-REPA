import { create } from "zustand";

export interface ContextState {
  run: string;
  horizon: string;
  config: string;
  well: string;
  windowMin: string;
  search: string;
  setField: (key: keyof Omit<ContextState, "setField" | "syncFromUrl">, value: string) => void;
  syncFromUrl: () => void;
}

function readParams() {
  if (typeof window === "undefined") {
    return { run: "", horizon: "", config: "", well: "", windowMin: "60", search: "" };
  }
  const q = new URLSearchParams(window.location.search);
  return {
    run: q.get("run") ?? "",
    horizon: q.get("h") ?? q.get("horizon") ?? "",
    config: q.get("cfg") ?? q.get("config") ?? "",
    well: q.get("well") ?? "",
    windowMin: q.get("win") ?? "60",
    search: "",
  };
}

export const useContextStore = create<ContextState>((set, get) => ({
  ...readParams(),
  setField: (key, value) => {
    set({ [key]: value } as Partial<ContextState>);
    if (typeof window !== "undefined" && key !== "search") {
      const q = new URLSearchParams(window.location.search);
      const paramKey = key === "horizon" ? "h" : key === "config" ? "cfg" : key === "windowMin" ? "win" : key;
      if (value) q.set(paramKey, value);
      else q.delete(paramKey);
      const suffix = q.toString();
      window.history.replaceState({}, "", `${window.location.pathname}${suffix ? `?${suffix}` : ""}`);
      const next = get();
      window.dispatchEvent(
        new CustomEvent("guardrepa:context", {
          detail: { run: next.run, h: next.horizon, cfg: next.config, well: next.well },
        }),
      );
    }
    if (typeof window !== "undefined" && key === "search") {
      window.dispatchEvent(new CustomEvent<string>("guardrepa:search", { detail: value }));
    }
  },
  syncFromUrl: () => {
    set(readParams());
  },
}));
