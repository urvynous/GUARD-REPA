import type { ReactNode } from "react";
import { EChartBox } from "../components/EChartBox";
import { chartColors } from "../lib/chartTheme";

export interface LeakageBarRow {
  config: string;
  random10: number;
  lowo: number;
  prevalence: number;
}

export function LeakageBars({ rows }: { rows: LeakageBarRow[] }): ReactNode {
  const configs = rows.map(r => r.config);
  const prevalence = rows[0]?.prevalence ?? 0.139;

  const option = {
    tooltip: {
      trigger: "axis",
      axisPointer: { type: "shadow" },
    },
    legend: {
      top: 4,
      left: "center",
      itemGap: 24,
      data: ["Uji Acak (random10)", "Sumur Baru (LOWO)"],
      textStyle: { color: chartColors.textSub, fontSize: 12 },
    },
    grid: { left: 56, right: 76, top: 48, bottom: 60 },
    xAxis: {
      type: "category",
      data: configs,
      axisLabel: {
        interval: 0,
        rotate: 12,
        color: chartColors.textMain,
        fontSize: 10.5,
        fontWeight: 500,
      },
      axisLine: { lineStyle: { color: chartColors.axisLine } },
    },
    yAxis: {
      type: "value",
      name: "PR-AUC",
      nameGap: 14,
      min: 0,
      max: 0.70,
      axisLabel: { color: chartColors.textSub, formatter: (v: number) => v.toFixed(2) },
      splitLine: { lineStyle: { color: chartColors.gridLine } },
    },
    series: [
      {
        name: "Uji Acak (random10)",
        type: "bar",
        barMaxWidth: 28,
        itemStyle: { color: chartColors.blue, borderRadius: [5, 5, 0, 0] },
        data: rows.map(r => r.random10),
        markLine: {
          silent: true,
          symbol: "none",
          lineStyle: { color: chartColors.teal, type: "dashed", width: 2 },
          label: {
            formatter: `π = ${prevalence.toFixed(3)}`,
            position: "end",
            backgroundColor: "#FFFFFF",
            borderColor: "#17A2B8",
            borderWidth: 1,
            padding: [2, 6],
            borderRadius: 4,
            color: "#17A2B8",
            fontSize: 11,
            fontWeight: 600,
          },
          data: [{ yAxis: prevalence }],
        },
      },
      {
        name: "Sumur Baru (LOWO)",
        type: "bar",
        barMaxWidth: 28,
        itemStyle: { color: chartColors.purple, borderRadius: [5, 5, 0, 0] },
        data: rows.map(r => r.lowo),
      },
    ],
  };

  return <EChartBox option={option} className="min-h-[320px] w-full" />;
}
