/** Stand-in for "echarts/core" (jsdom has no canvas): records chart instances. */
import { vi } from "vitest";

export interface FakeChart {
  setOption: ReturnType<typeof vi.fn>;
  resize: ReturnType<typeof vi.fn>;
  dispose: ReturnType<typeof vi.fn>;
}

export const charts: FakeChart[] = [];
export const use = vi.fn();
export const init = vi.fn(() => {
  const chart: FakeChart = { setOption: vi.fn(), resize: vi.fn(), dispose: vi.fn() };
  charts.push(chart);
  return chart;
});
