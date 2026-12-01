import type { ReactNode } from "react";
import type { Evidence } from "../lib/schemas";

export type NCounts = { nWells?: number; nEvents?: number; nPoints?: number };

const evidenceStyle: Record<Evidence, string> = {
  ACTUAL: "border-[#00CCCC]/50 bg-[#00CCCC]/10 text-[#0F766E]",
  DERIVED: "border-[#0DCAF0]/50 bg-[#0DCAF0]/10 text-[#0E7490]",
  MODEL: "border-[#6F42C1]/35 bg-[#6F42C1]/10 text-[#6F42C1]",
  ESTIMATE: "border-[#F59E0B]/45 bg-[#FFFBEB] text-[#92400E]",
  ILLUSTRATIVE: "illustrative-badge border-[#6F42C1]/40 bg-[#F3EEFA] text-[#5A32A3]",
  UNAVAILABLE: "border-[#E2E8F0] bg-[#F8F9FA] text-[#596882]",
};

const evidenceGlyph: Record<Evidence, string> = {
  ACTUAL: "●",
  DERIVED: "◇",
  MODEL: "◆",
  ESTIMATE: "≈",
  ILLUSTRATIVE: "┄",
  UNAVAILABLE: "—",
};

const evidenceLabel: Record<Evidence, string> = {
  ACTUAL: "ACTUAL · Data asli",
  DERIVED: "DERIVED · Olahan",
  MODEL: "MODEL · Evaluasi",
  ESTIMATE: "ESTIMATE · Perkiraan",
  ILLUSTRATIVE: "ILLUSTRATIVE · Simulasi",
  UNAVAILABLE: "UNAVAILABLE",
};

export function EvidenceBadge({
  evidence,
  ci,
  nWells,
  nEvents,
  nPoints,
  counts,
  showCounts = true,
  compact = false,
}: {
  evidence: Evidence;
  ci?: [number, number];
  nWells?: number;
  nEvents?: number;
  nPoints?: number;
  counts?: NCounts;
  showCounts?: boolean;
  compact?: boolean;
}): ReactNode {
  const resolved = counts ?? { nWells, nEvents, nPoints };
  return (
    <div className="evidence-meta flex flex-wrap items-center gap-x-2.5 gap-y-1 text-[11px] leading-5 text-[#596882]">
      <span
        className={`inline-flex items-center gap-1 whitespace-nowrap rounded-md border px-2 py-0.5 text-[11px] font-semibold tracking-wide ${evidenceStyle[evidence]}`}
        aria-label={`Kelas bukti ${evidence}`}
        title={evidenceLabel[evidence]}
      >
        <span aria-hidden="true">{evidenceGlyph[evidence]}</span>
        <span>{compact ? evidence : evidenceLabel[evidence]}</span>
      </span>
      {showCounts && (
        <>
          <span className="mono whitespace-nowrap">n_wells={resolved.nWells ?? "—"}</span>
          <span className="mono whitespace-nowrap">n_events={resolved.nEvents ?? "—"}</span>
          <span className="mono whitespace-nowrap">
            n_points={resolved.nPoints !== undefined ? resolved.nPoints.toLocaleString("id-ID") : "—"}
          </span>
        </>
      )}
      {ci && (
        <span className="mono whitespace-nowrap text-[#1C273C]">
          CI95 [{ci[0].toFixed(3)}, {ci[1].toFixed(3)}]
        </span>
      )}
    </div>
  );
}
