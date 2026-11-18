import type { EChartsCoreOption } from "echarts/core";

import { text } from "@/config/text";
import { formatPercent } from "@/utils/format";

import { axisStyle, baseOption, type ChartLook } from "./chartLook";

/** Horizontal bars, one per class in backend order; the predicted class highlighted. */
export function probabilityOption(
  look: ChartLook,
  probabilities: Record<string, number>,
  predictedClass: string | null,
): EChartsCoreOption {
  const names = Object.keys(probabilities);
  const axis = axisStyle(look);
  return {
    ...baseOption(look, text.charts.probabilities),
    grid: { left: look.gap, right: look.gap * 6, top: look.gap, bottom: look.gap, containLabel: true },
    xAxis: {
      type: "value",
      min: 0,
      max: 1,
      ...axis,
      axisLabel: { ...axis.axisLabel, formatter: (v: number) => formatPercent(v) },
    },
    yAxis: { type: "category", data: names, inverse: true, ...axis, splitLine: { show: false } },
    tooltip: { ...baseOption(look, "").tooltip, trigger: "axis", valueFormatter: (v: number) => formatPercent(v) },
    series: [
      {
        type: "bar",
        data: names.map((name) => ({
          value: probabilities[name],
          itemStyle: { color: name === predictedClass ? look.predicted : look.other },
        })),
        label: {
          show: true,
          position: "right",
          color: look.title,
          formatter: (p: { value: number }) => formatPercent(p.value),
        },
      },
    ],
  };
}
