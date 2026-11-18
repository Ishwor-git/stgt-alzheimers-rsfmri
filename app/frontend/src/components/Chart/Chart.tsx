/**
 * Apache ECharts in React (our own thin wrapper). Options come from builders in
 * features/charts, already resolved to the active theme's colours; the height
 * comes from components.chart.sizes.
 *
 * Not re-exported from components/index.ts, so ECharts stays out of the main
 * bundle (only the lazily loaded prediction page imports it).
 */
import { BarChart, HeatmapChart } from "echarts/charts";
import {
  AriaComponent,
  DataZoomComponent,
  GridComponent,
  TooltipComponent,
  VisualMapComponent,
} from "echarts/components";
import { type EChartsCoreOption, type EChartsType, init, use as registerEChartsParts } from "echarts/core";
import { CanvasRenderer } from "echarts/renderers";
import { useEffect, useRef } from "react";

import { type ChartSize, components } from "@/config/components";

import { entrySlots, slotStyle } from "../slots";
import styles from "./Chart.module.css";

registerEChartsParts([BarChart, HeatmapChart, GridComponent, TooltipComponent, VisualMapComponent, DataZoomComponent, AriaComponent, CanvasRenderer]);

interface ChartProps {
  option: EChartsCoreOption;
  /** Accessible description of what the chart shows. */
  label: string;
  size?: ChartSize;
}

export function Chart({ option, label, size = "md" }: ChartProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const chartRef = useRef<EChartsType | null>(null);

  useEffect(() => {
    const el = containerRef.current;
    if (!el) return;
    const chart = init(el, undefined, { renderer: "canvas" });
    chartRef.current = chart;
    const observer = typeof ResizeObserver === "undefined" ? null : new ResizeObserver(() => chart.resize());
    observer?.observe(el);
    return () => {
      observer?.disconnect();
      chart.dispose();
      chartRef.current = null;
    };
  }, []);

  useEffect(() => {
    chartRef.current?.setOption(option, { notMerge: true });
  }, [option]);

  return (
    <div
      ref={containerRef}
      role="img"
      aria-label={label}
      className={styles.chart}
      style={slotStyle(entrySlots(`--chart-${size}`, components.chart.sizes[size]))}
    />
  );
}
