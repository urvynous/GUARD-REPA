import type { ReactNode } from "react";
import { useEffect } from "react";
import { Link } from "react-router-dom";
import { ChevronDown, ChevronRight as BreadcrumbArrow, Info, X } from "lucide-react";
import type { Evidence } from "../lib/schemas";
import { EvidenceBadge, type NCounts } from "./EvidenceBadge";

export { DataTable, type TableRow, type TableValue } from "./DataTable";
export { EvidenceBadge, type NCounts } from "./EvidenceBadge";
export { notify, StateView } from "./StateView";
export { downloadRowsCsv } from "../lib/export";

export function PageHeader({
  title,
  section = "Analytics",
  question,
  evidence = "UNAVAILABLE",
  counts,
}: {
  title: string;
  section?: string;
  question: string;
  evidence?: Evidence;
  counts?: NCounts;
}): ReactNode {
  return (
    <header className="mb-5 rounded-2xl border border-white/[0.08] bg-gradient-to-r from-[#111522] via-[#171B2A] to-[#1C2133] p-6 shadow-card">
      <nav aria-label="Breadcrumb" className="mb-2 flex items-center gap-1.5 text-[11px] font-medium text-[#64748B]">
        <Link to="/" className="hover:text-[#F8FAFC]">GUARD-REPA</Link>
        <BreadcrumbArrow size={12} />
        <span>{section}</span>
        <BreadcrumbArrow size={12} />
        <span className="text-[#A855F7]">{title}</span>
      </nav>

      <div className="flex flex-col gap-4 lg:flex-row lg:items-start lg:justify-between">
        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-3">
            <h1 className="text-[24px] font-bold tracking-tight text-[#F8FAFC] sm:text-[28px]">{title}</h1>
            <details className="how-to-read relative">
              <summary className="focus-ring inline-flex cursor-pointer list-none items-center gap-1.5 rounded-full border border-white/[0.12] bg-[#1C2133] px-3 py-1 text-xs font-medium text-[#94A3B8] hover:border-[#A855F7]/50 hover:text-[#F8FAFC]">
                <Info size={13} className="text-[#A855F7]" />
                Panduan Baca
                <ChevronDown size={13} />
              </summary>
              <div className="absolute left-0 top-9 z-30 w-80 rounded-xl border border-white/[0.12] bg-[#1C2133] p-3.5 text-xs leading-5 text-[#94A3B8] shadow-popover">
                Bandingkan angka hanya dalam konteks run, horizon, dan model yang dipilih. Periksa kelas bukti, penyebut (
                <code className="mono text-[#22D3EE]">n_wells, n_events, n_points</code>), dan CI 95%.{" "}
                <Link className="font-semibold text-[#A855F7] underline underline-offset-2" to="/methods">
                  Buka Methods &amp; Glossary
                </Link>
              </div>
            </details>
          </div>
          <p className="mt-1.5 max-w-3xl text-sm leading-6 text-[#94A3B8]">{question}</p>
        </div>
        <div className="shrink-0 rounded-xl border border-white/[0.08] bg-[#111522] px-3 py-2">
          <EvidenceBadge evidence={evidence} counts={counts} />
        </div>
      </div>
    </header>
  );
}

export function DetailDrawer({
  open,
  title,
  children,
  onClose,
}: {
  open: boolean;
  title: string;
  children: ReactNode;
  onClose: () => void;
}): ReactNode {
  useEffect(() => {
    if (!open) return;
    const close = (): void => onClose();
    window.addEventListener("guardrepa:close-drawer", close);
    return () => window.removeEventListener("guardrepa:close-drawer", close);
  }, [open, onClose]);

  if (!open) return null;
  return (
    <div
      className="fixed inset-0 z-50 bg-black/60 backdrop-blur-[1px]"
      role="presentation"
      onMouseDown={event => {
        if (event.target === event.currentTarget) onClose();
      }}
    >
      <aside
        role="dialog"
        aria-modal="true"
        aria-label={title}
        className="drawer-panel absolute inset-y-0 right-0 w-full max-w-xl overflow-y-auto border-l border-white/[0.1] bg-[#171B2A] p-6 text-[#F8FAFC] shadow-popover"
      >
        <div className="mb-5 flex items-center justify-between border-b border-white/[0.08] pb-3">
          <h2 className="text-lg font-semibold text-[#F8FAFC]">{title}</h2>
          <button aria-label="Tutup detail" className="focus-ring rounded-lg p-2 text-[#94A3B8] hover:bg-white/5 hover:text-[#F8FAFC]" onClick={onClose}>
            <X size={18} />
          </button>
        </div>
        {children}
      </aside>
    </div>
  );
}
