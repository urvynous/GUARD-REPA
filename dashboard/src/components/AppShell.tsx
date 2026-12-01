import type { ReactNode } from "react";
import { useEffect, useState } from "react";
import { AlertTriangle, Check } from "lucide-react";
import { ContextBar } from "./ContextBar";

function ToastHost(): ReactNode {
  const [message, setMessage] = useState("");
  useEffect(() => {
    let timer = 0;
    const handler = (event: Event): void => {
      const custom = event as CustomEvent<string>;
      setMessage(custom.detail);
      window.clearTimeout(timer);
      timer = window.setTimeout(() => setMessage(""), 2600);
    };
    window.addEventListener("guardrepa:toast", handler);
    return () => {
      window.clearTimeout(timer);
      window.removeEventListener("guardrepa:toast", handler);
    };
  }, []);

  return message ? (
    <div
      role="status"
      aria-live="polite"
      className="toast-host fixed bottom-5 right-5 z-[80] flex items-center gap-2 rounded-[10px] border border-[#E2E8F0] bg-white px-4 py-3 text-sm font-medium text-[#1C273C] shadow-popover"
    >
      <Check size={16} className="text-[#17A2B8]" />
      {message}
    </div>
  ) : null;
}

export function AppShell({ children }: { children: ReactNode }): ReactNode {
  return (
    <div className="min-h-screen bg-[#F8F9FA] text-[#1C273C]">
      <header className="sticky top-0 z-40 border-b border-[#E2E8F0] bg-white shadow-[0_1px_3px_rgba(28,39,60,0.05)]">
        <div className="mx-auto flex max-w-[1440px] flex-wrap items-center justify-between gap-4 px-6 py-3">
          <div className="flex flex-wrap items-center gap-3">
            <a href="#top" className="flex items-center gap-2.5 no-underline">
              <span className="grid h-8 w-8 place-items-center rounded-lg bg-[#6F42C1] text-sm font-bold text-white shadow-sm">
                G
              </span>
              <div>
                <div className="text-base font-bold leading-tight tracking-tight text-[#1C273C]">
                  GUARD-REPA
                </div>
                <div className="text-[11px] font-medium text-[#596882]">
                  Executive NPT &amp; Leakage Audit
                </div>
              </div>
            </a>
            <div
              role="banner"
              className="inline-flex items-center gap-1.5 rounded-full border border-[#F59E0B]/40 bg-[#FFFBEB] px-3 py-1 text-[11px] font-semibold tracking-wide text-[#92400E]"
            >
              <AlertTriangle size={13} className="shrink-0 text-[#F59E0B]" aria-hidden="true" />
              <span>EKSPERIMENTAL — bukan sistem operasional</span>
            </div>
          </div>

          <ContextBar />
        </div>
      </header>

      <main id="top" className="min-w-0">
        {children}
      </main>

      <ToastHost />
    </div>
  );
}
