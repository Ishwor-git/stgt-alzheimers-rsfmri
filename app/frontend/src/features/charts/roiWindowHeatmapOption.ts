import type { EChartsCoreOption } from "echarts/core";

import type { AtlasRoi, Explanation } from "@/api";
import { text } from "@/config/text";
import { formatScore, formatSeconds } from "@/utils/format";

import { orderByNetwork } from "../atlas/networks";
import { axisStyle, baseOption, type ChartLook } from "./chartLook";

/** ROI rows grouped by network (network name shown at each group's first row) × window columns. */
export function roiWindowHeatmapOption(
  look: ChartLook,
  explanation: Explanation,
  atlas: readonly AtlasRoi[],
): EChartsCoreOption {
  const axis = axisStyle(look);
  const rows = orderByNetwork(atlas).filter((roi) => roi.index < explanation.roi_window_importance.length);
  const groupStart = new Map<number, string>();
  rows.forEach((roi, i) => {
    if (i === 0 || rows[i - 1]?.network !== roi.network) groupStart.set(i, roi.network_full_name);
  });
  const data = rows.flatMap((roi, r) =>
    (explanation.roi_window_importance[roi.index] ?? []).map((value, w) => [w, r, value]),
  );
  return {
    ...baseOption(look, text.charts.heatmap),
    grid: { left: look.gap, right: look.gap, top: look.gap, bottom: look.gap * 8, containLabel: true },
    xAxis: {
      type: "category",
      data: explanation.window_start_s.map((s) => formatSeconds(s)),
      name: text.charts.windowAxis,
      nameLocation: "middle",
      nameGap: look.gap * 4,
      ...axis,
      splitArea: { show: false },
    },
    yAxis: {
      type: "category",
      data: rows.map((roi) => roi.label),
      inverse: true,
      ...axis,
      axisTick: { show: false },
      axisLabel: { ...axis.axisLabel, interval: 0, formatter: (_v: string, i: number) => groupStart.get(i) ?? "" },
    },
    visualMap: {
      min: 0,
      max: 1,
      orient: "horizontal",
      left: "center",
      bottom: 0,
      itemHeight: look.gap * 20,
      text: [text.brain.high, text.brain.low],
      textStyle: { color: look.text, fontSize: look.fontSize },
      inRange: { color: [...look.importance] },
    },
    tooltip: {
      ...baseOption(look, "").tooltip,
      formatter: (p: { value: [number, number, number] }) => {
        const [w, r, value] = p.value;
        const roi = rows[r];
        return roi ? `${roi.label} (${roi.network_full_name}) · ${formatSeconds(explanation.window_start_s[w] ?? 0)}: ${formatScore(value)}` : "";
      },
    },
    series: [{ type: "heatmap", data, progressive: 0 }],
  };
}
