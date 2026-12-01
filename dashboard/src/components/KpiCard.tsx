import type { ReactNode } from "react";
import { Activity, AlertTriangle, CircleHelp, Database, Gauge } from "lucide-react";
import type { Evidence } from "../lib/schemas";
import { EvidenceBadge } from "./EvidenceBadge";

export function KpiCard({
  id,
  title,
  description,
  value,
  unit,
  evidence,
  nWells,
  nEvents,
  nPoints,
  ci,
  definition,
  formula,
  runId,
  artifact,
  accentHex = "#6F42C1",
  iconType = "model",
}: {
  id: string;
  title: string;
  description?: string;
  value: string | number;
  unit?: string;
  evidence: Evidence;
  nWells?: number;
  nEvents?: number;
  nPoints?: number;
  ci?: [number, number];
  definition?: string;
  formula?: string;
  runId?: string;
  artifact?: string;
  accentHex?: "#6F42C1" | "#007BFF" | "#17A2B8" | "#00CCCC";
  iconType?: "model" | "leakage" | "calibration" | "data";
}): ReactNode {
  const Icon =
    iconType === "leakage"
      ? AlertTriangle
      : iconType === "calibration"
      ? Gauge
      : iconType === "data"
      ? Database
      : Activity;

  return (
    <article
      className="kpi-card flex flex-col justify-between rounded-[10px] border border-[#E2E8F0] border-t-[3px] bg-white p-5 shadow-[0_1px_3px_rgba(28,39,60,0.05)] transition-shadow hover:shadow-[0_4px_14px_rgba(28,39,60,0.08)]"
      style={{ borderTopColor: accentHex }}
    >
      <div>
        <div className="mb-3 flex items-center justify-between gap-2">
          <span
            className="grid h-9 w-9 shrink-0 place-items-center rounded-lg"
            style={{ backgroundColor: `${accentHex}15`, color: accentHex }}
            aria-hidden="true"
          >
            <Icon size={17} />
          </span>
          <EvidenceBadge evidence={evidence} showCounts={false} compact />
        </div>
        <div className="text-[13.5px] font-semibold leading-snug text-[#1C273C]" id={id}>
          {title}
        </div>
        {description && <p className="mt-1 text-xs leading-5 text-[#596882]">{description}</p>}
      </div>

      <div className="mt-4">
        <div
          className="mono flex flex-wrap items-baseline gap-1.5 text-[28px] font-bold leading-tight tracking-tight"
          style={{ color: accentHex === "#007BFF" ? "#007BFF" : "#1C273C" }}
        >
          <span className="whitespace-nowrap">{value}</span>
          {unit && <span className="whitespace-nowrap text-xs font-medium text-[#596882]">{unit}</span>}
        </div>
        <div className="mono mt-1.5 text-[11px] text-[#596882]">
          {ci ? `CI 95% [${ci[0].toFixed(3)}, ${ci[1].toFixed(3)}]` : "CI 95% — tidak dihitung"}
        </div>
        <div className="mt-3 flex items-center justify-between gap-2 border-t border-[#E2E8F0] pt-2.5">
          <div className="mono flex flex-wrap gap-x-2 text-[10px] text-[#596882]">
            <span>n_wells={nWells ?? "—"}</span>
            <span>n_events={nEvents ?? "—"}</span>
            <span>n_points={nPoints !== undefined ? nPoints.toLocaleString("id-ID") : "—"}</span>
          </div>
          {definition && (
            <details className="relative shrink-0">
              <summary
                className="focus-ring grid h-7 w-7 cursor-pointer list-none place-items-center rounded-lg text-[#596882] hover:bg-[#F8F9FA] hover:text-[#1C273C]"
                aria-label={`Definisi ${title}`}
                title={`Definisi ${title}`}
              >
                <CircleHelp size={15} />
              </summary>
              <div className="absolute bottom-8 right-0 z-30 w-64 rounded-[10px] border border-[#E2E8F0] bg-white p-3 text-xs leading-5 shadow-popover">
                <div className="font-semibold text-[#1C273C]">{title}</div>
                <p className="mt-1 text-[#596882]">{definition}</p>
                <p className="mono mt-2 text-[#6F42C1]">{formula ?? "—"}</p>
              </div>
            </details>
          )}
        </div>
        {artifact && (
          <div className="mt-1.5 truncate text-[10px] text-[#596882]">
            Artefak:{" "}
            <a className="mono text-[#007BFF] underline underline-offset-2" href="#section-governance">
              {runId ?? "dataset-level"}
            </a>
            <span className="mono"> · {artifact}</span>
          </div>
        )}
      </div>
    </article>
  );
}
