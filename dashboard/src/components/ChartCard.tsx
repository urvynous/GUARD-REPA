import type { ReactNode } from "react";
import { useRef, useState } from "react";
import { FileDown, Table2 } from "lucide-react";
import type { Evidence } from "../lib/schemas";
import { downloadChartCanvasPng, downloadRowsCsv } from "../lib/export";
import type { TableRow } from "./DataTable";
import { DataTable } from "./DataTable";
import type { NCounts } from "./EvidenceBadge";
import { EvidenceBadge } from "./EvidenceBadge";
import { notify, StateView } from "./StateView";

export function ChartCard({
  title,
  unit,
  subtitle,
  evidence = "MODEL",
  ci,
  counts,
  children,
  dataRows,
  onDownloadCsv,
  accentHex = "#6F42C1",
}: {
  title: string;
  unit?: string;
  subtitle?: string;
  evidence?: Evidence;
  ci?: [number, number];
  counts?: NCounts;
  children: ReactNode;
  dataRows?: TableRow[];
  onDownloadCsv?: () => void;
  accentHex?: string;
}): ReactNode {
  const [table, setTable] = useState(false);
  const chartRootRef = useRef<HTMLDivElement>(null);

  function handlePng(): void {
    const ok = downloadChartCanvasPng(chartRootRef.current, title);
    if (ok) notify("PNG grafik diekspor");
    else notify("Grafik tidak menyediakan kanvas untuk ekspor");
  }

  return (
    <article
      className="chart-card rounded-[10px] border border-[#E2E8F0] border-t-[3px] bg-white p-5 shadow-[0_1px_3px_rgba(28,39,60,0.05)]"
      style={{ borderTopColor: accentHex }}
    >
      <div className="mb-4 space-y-2 border-b border-[#E2E8F0] pb-3.5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h2 className="text-[16px] font-semibold text-[#1C273C]">
            {title}
            {unit ? <span className="ml-1.5 text-xs font-normal text-[#596882]">({unit})</span> : null}
          </h2>
          <div className="no-print flex shrink-0 flex-wrap gap-1.5">
            <button
              className="focus-ring control-button whitespace-nowrap"
              onClick={() => setTable(value => !value)}
            >
              <Table2 size={14} />
              {table ? "Lihat Grafik" : "Lihat sebagai Tabel"}
            </button>
            <button
              className="focus-ring control-button whitespace-nowrap"
              disabled={table}
              title="Unduh grafik sebagai PNG"
              onClick={handlePng}
            >
              <FileDown size={14} />
              Unduh PNG
            </button>
            <button
              className="focus-ring control-button whitespace-nowrap"
              disabled={!dataRows?.length && !onDownloadCsv}
              title={!dataRows?.length && !onDownloadCsv ? "Tidak ada data CSV" : "Unduh data CSV"}
              onClick={() => {
                if (onDownloadCsv) onDownloadCsv();
                else if (dataRows) {
                  downloadRowsCsv(dataRows, `${title}.csv`);
                  notify("CSV grafik diekspor");
                }
              }}
            >
              <FileDown size={14} />
              Unduh CSV
            </button>
          </div>
        </div>
        {subtitle && <p className="text-xs leading-5 text-[#596882]">{subtitle}</p>}
        <EvidenceBadge evidence={evidence} ci={ci} counts={counts} showCounts={false} />
      </div>
      <div ref={chartRootRef} data-chart-root className="min-h-[300px] min-w-0 w-full">
        {table ? (
          dataRows?.length ? (
            <DataTable rows={dataRows} />
          ) : (
            <StateView state="empty" message="Belum ada baris sumber untuk ditampilkan." />
          )
        ) : (
          children
        )}
      </div>
    </article>
  );
}
