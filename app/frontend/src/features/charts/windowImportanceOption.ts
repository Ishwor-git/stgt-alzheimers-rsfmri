import type { EChartsCoreOption } from "echarts/core";

import type { Explanation } from "@/api";
import { text } from "@/config/text";
import { formatScore, formatSeconds } from "@/utils/format";

import { axisStyle, baseOption, type ChartLook } from "./chartLook";

/** One bar per sliding window, labelled by its start time. */
export function windowImportanceOption(look: ChartLook, explanation: Explanation): EChartsCoreOption {
  const axis = axisStyle(look);
  const starts = explanation.window_start_s.map((s) => formatSeconds(s));
  return {
    ...baseOption(look, text.charts.windows),
    grid: { left: look.gap, right: look.gap, top: look.gap * 2, bottom: look.gap, containLabel: true },
    xAxis: { type: "category", data: starts, name: text.charts.windowAxis, nameLocation: "middle", nameGap: look.gap * 4, ...axis },
    yAxis: { type: "value", min: 0, max: 1, name: text.charts.importance, ...axis },
    tooltip: {
      ...baseOption(look, "").tooltip,
      trigger: "axis",
      formatter: (params: Array<{ dataIndex: number; value: number }>) => {
        const p = params[0];
        if (!p) return "";
        const start = explanation.window_start_s[p.dataIndex] ?? 0;
        return `${formatSeconds(start)} – ${formatSeconds(start + explanation.window_seconds)}: ${formatScore(p.value)}`;
      },
    },
    series: [{ type: "bar", data: explanation.window_importance, itemStyle: { color: look.windowBar } }],
  };
}
