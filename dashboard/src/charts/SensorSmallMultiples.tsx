import type { ReactNode } from "react";
import * as echarts from "echarts/core";
import { EChartBox } from "../components/EChartBox";
import { EvidenceBadge } from "../components/EvidenceBadge";
import { chartColors } from "../lib/chartTheme";

export interface ReplayChannelMeta {
  id: string;
  label: string;
  unit: string;
}

function formatAxisTick(v: number): string {
  if (v === 0) return "0";
  const abs = Math.abs(v);
  if (abs >= 1_000_000) return `${(v / 1_000_000).toFixed(1)}M`;
  if (abs >= 10_000) return `${(v / 1000).toFixed(0)}k`;
  if (abs < 0.05) return v.toFixed(4);
  if (abs < 1) return v.toFixed(2);
  return Number(v.toFixed(1)).toString();
}

export function SensorSmallMultiples({
  channels,
  timestamps,
  points,
  nEvents,
}: {
  channels: ReplayChannelMeta[];
  timestamps: string[];
  points: Array<Record<string, string | number | null>>;
  nEvents: number;
}): ReactNode {
  const shortTimes = timestamps.map(t => (t.length >= 16 ? t.slice(5, 16).replace("T", " ") : t));

  // Filter strictly to the 2 required parameters: SPP & ROP (fallback to available if missing)
  const sppMeta = channels.find(c => c.id === "spp") ?? { id: "spp", label: "Tekanan Pompa (SPP)", unit: "Pa" };
  const ropMeta = channels.find(c => c.id === "rop") ?? { id: "rop", label: "Laju Penetrasi (ROP)", unit: "m/s" };

  const pair = [
    {
      meta: sppMeta,
      color: "#6F42C1",
      gradTop: "rgba(111, 66, 193, 0.24)",
      gradBottom: "rgba(111, 66, 193, 0.02)",
    },
    {
      meta: ropMeta,
      color: "#00CCCC",
      gradTop: "rgba(0, 204, 204, 0.24)",
      gradBottom: "rgba(0, 204, 204, 0.02)",
    },
  ];

  return (
    <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
      {pair.map(({ meta, color, gradTop, gradBottom }) => {
        const values = points.map(pt => {
          const v = pt[meta.id];
          return typeof v === "number" ? v : null;
        });
        const numericVals = values.filter((v): v is number => v !== null);
        const latestVal = numericVals.length ? numericVals[numericVals.length - 1] : null;
        const isFlatZero = numericVals.length > 0 && numericVals.every(v => Math.abs(v) < 1e-9);

        const option = {
          animation: false,
          tooltip: {
            trigger: "axis",
            axisPointer: { type: "cross" },
          },
          grid: { left: 64, right: 20, top: 20, bottom: 38 },
          xAxis: {
            type: "category",
            data: shortTimes,
            boundaryGap: false,
            axisLabel: {
              color: chartColors.textSub,
              fontSize: 10,
              interval: Math.max(1, Math.floor(shortTimes.length / 6)),
            },
            axisLine: { lineStyle: { color: chartColors.axisLine } },
          },
          yAxis: {
            type: "value",
            scale: true,
            min: isFlatZero ? 0 : undefined,
            max: isFlatZero ? 1 : undefined,
            axisLabel: {
              color: chartColors.textSub,
              fontSize: 10.5,
              formatter: formatAxisTick,
            },
            splitLine: { lineStyle: { color: chartColors.gridLine } },
          },
          dataZoom: [{ type: "inside", xAxisIndex: 0, zoomOnMouseWheel: "shift" }],
          series: [
            {
              name: `${meta.label} (${meta.unit})`,
              type: "line",
              showSymbol: false,
              smooth: false,
              lineStyle: { color, width: 2.2 },
              areaStyle: {
                color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
                  { offset: 0, color: gradTop },
                  { offset: 1, color: gradBottom },
                ]),
              },
              data: values,
            },
          ],
        };

        return (
          <article
            key={meta.id}
            className="chart-card rounded-[10px] border border-[#E2E8F0] border-t-[3px] bg-white p-5 shadow-[0_1px_3px_rgba(28,39,60,0.05)]"
            style={{ borderTopColor: color }}
          >
            <div className="mb-3 space-y-2 border-b border-[#E2E8F0] pb-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h3 className="flex items-center gap-2 text-[16px] font-semibold text-[#1C273C]">
                  <span className="inline-block h-2.5 w-2.5 shrink-0 rounded-full" style={{ backgroundColor: color }} />
                  {meta.label}
                </h3>
                <span className="mono rounded-md border border-[#E2E8F0] bg-[#F8F9FA] px-2.5 py-1 text-xs font-semibold text-[#1C273C]">
                  Terkini: {latestVal !== null ? `${formatAxisTick(latestVal)} ${meta.unit}` : `— ${meta.unit}`}
                  {isFlatZero ? " (konstan 0)" : ""}
                </span>
              </div>
              <EvidenceBadge
                evidence="ACTUAL"
                nWells={1}
                nEvents={nEvents}
                nPoints={points.length}
              />
            </div>
            <EChartBox option={option} group="overview-sensors" className="min-h-[280px] w-full" />
          </article>
        );
      })}
    </div>
  );
}
