import * as echarts from "echarts/core";

export const chartColors = {
  purple: "#6F42C1",
  blue: "#007BFF",
  turquoise: "#00CCCC",
  cyan: "#0DCAF0",
  teal: "#17A2B8",
  textMain: "#1C273C",
  textSub: "#596882",
  border: "#E2E8F0",
  gridLine: "#EEF2F7",
  axisLine: "#CBD5E1",
} as const;

export const ECHARTS_PALETTE = [
  chartColors.purple,
  chartColors.blue,
  chartColors.turquoise,
  chartColors.cyan,
  chartColors.teal,
];

let registered = false;

export function ensureGuardrepaTheme(): void {
  if (registered) return;
  echarts.registerTheme("guardrepa", {
    color: ECHARTS_PALETTE,
    backgroundColor: "transparent",
    textStyle: {
      fontFamily: "Poppins, Inter, system-ui, sans-serif",
      color: "#1C273C",
    },
    title: {
      textStyle: { color: "#1C273C", fontWeight: 600, fontSize: 14 },
      subtextStyle: { color: "#596882", fontSize: 12 },
    },
    legend: {
      textStyle: { color: "#596882", fontSize: 12 },
    },
    categoryAxis: {
      axisLine: { lineStyle: { color: "#CBD5E1" } },
      axisTick: { lineStyle: { color: "#CBD5E1" } },
      axisLabel: { color: "#596882" },
      splitLine: { lineStyle: { color: "#EEF2F7" } },
    },
    valueAxis: {
      axisLine: { lineStyle: { color: "#CBD5E1" } },
      axisTick: { lineStyle: { color: "#CBD5E1" } },
      axisLabel: { color: "#596882" },
      nameTextStyle: { color: "#596882" },
      splitLine: { lineStyle: { color: "#EEF2F7" } },
    },
    axisPointer: {
      lineStyle: { color: "#6F42C1", width: 1.5, type: "dashed" },
      crossStyle: { color: "#007BFF", width: 1, type: "dashed" },
      label: { backgroundColor: "#1C273C", color: "#FFFFFF" },
    },
    tooltip: {
      backgroundColor: "#FFFFFF",
      borderColor: "#E2E8F0",
      borderWidth: 1,
      textStyle: { color: "#1C273C", fontSize: 12 },
    },
  });
  registered = true;
}
