import type { ReactNode } from "react";
import { EChartBox } from "../components/EChartBox";
import { chartColors } from "../lib/chartTheme";

export interface LeakageBarRow {
  config: string;
  random10: number;
  randomCi: [number, number];
  lowo: number;
  lowoCi: [number, number];
  prevalence: number;
}

export function LeakageBars({ rows }: { rows: LeakageBarRow[] }): ReactNode {
  const configs = rows.map(r => r.config);
  const prevalence = rows[0]?.prevalence ?? 0;

  function makeErrorData(isLowo: boolean) {
    return rows.map((r, idx) => {
      const ci = isLowo ? r.lowoCi : r.randomCi;
      return [idx, ci[0], ci[1]];
    });
  }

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
      max: (val: { max: number }) => Math.min(1, Math.max(0.3, Number((val.max * 1.18).toFixed(2)))),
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
      {
        name: "CI 95% Random",
        type: "custom",
        silent: true,
        legendHoverLink: false,
        tooltip: { show: false },
        renderItem: (_params: unknown, api: { value: (i: number) => number; coord: (p: [number, number]) => [number, number] }) => {
          const xIdx = api.value(0);
          const lo = api.coord([xIdx, api.value(1)]);
          const hi = api.coord([xIdx, api.value(2)]);
          const offset = -16;
          return {
            type: "group",
            children: [
              { type: "line", shape: { x1: lo[0] + offset, y1: lo[1], x2: hi[0] + offset, y2: hi[1] }, style: { stroke: "#0056B3", lineWidth: 1.6 } },
              { type: "line", shape: { x1: lo[0] + offset - 4, y1: hi[1], x2: lo[0] + offset + 4, y2: hi[1] }, style: { stroke: "#0056B3", lineWidth: 1.6 } },
              { type: "line", shape: { x1: lo[0] + offset - 4, y1: lo[1], x2: lo[0] + offset + 4, y2: lo[1] }, style: { stroke: "#0056B3", lineWidth: 1.6 } },
            ],
          };
        },
        data: makeErrorData(false),
        z: 10,
      },
      {
        name: "CI 95% LOWO",
        type: "custom",
        silent: true,
        legendHoverLink: false,
        tooltip: { show: false },
        renderItem: (_params: unknown, api: { value: (i: number) => number; coord: (p: [number, number]) => [number, number] }) => {
          const xIdx = api.value(0);
          const lo = api.coord([xIdx, api.value(1)]);
          const hi = api.coord([xIdx, api.value(2)]);
          const offset = 16;
          return {
            type: "group",
            children: [
              { type: "line", shape: { x1: lo[0] + offset, y1: lo[1], x2: hi[0] + offset, y2: hi[1] }, style: { stroke: "#4A2A82", lineWidth: 1.6 } },
              { type: "line", shape: { x1: lo[0] + offset - 4, y1: hi[1], x2: lo[0] + offset + 4, y2: hi[1] }, style: { stroke: "#4A2A82", lineWidth: 1.6 } },
              { type: "line", shape: { x1: lo[0] + offset - 4, y1: lo[1], x2: lo[0] + offset + 4, y2: lo[1] }, style: { stroke: "#4A2A82", lineWidth: 1.6 } },
            ],
          };
        },
        data: makeErrorData(true),
        z: 10,
      },
    ],
  };

  return <EChartBox option={option} className="min-h-[320px] w-full" />;
}
