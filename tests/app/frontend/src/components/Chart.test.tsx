import { render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { Chart } from "@/components/Chart/Chart";

import { charts, init } from "../mocks/echartsCore";

vi.mock("echarts/core", () => import("../mocks/echartsCore"));
vi.mock("echarts/charts", () => import("../mocks/echartsParts"));
vi.mock("echarts/components", () => import("../mocks/echartsParts"));
vi.mock("echarts/renderers", () => import("../mocks/echartsParts"));

afterEach(() => {
  charts.length = 0;
  init.mockClear();
});

describe("Chart", () => {
  it("initialises once, applies option updates and disposes on unmount", () => {
    const first = { series: [] };
    const second = { series: [{ type: "bar" }] };
    const { rerender, unmount } = render(<Chart option={first} label="Probabilities" size="sm" />);
    const el = screen.getByRole("img", { name: "Probabilities" });
    expect(el.style.getPropertyValue("--slot-height")).toBe("var(--chart-sm-height)");
    expect(init).toHaveBeenCalledOnce();
    rerender(<Chart option={second} label="Probabilities" size="sm" />);
    const chart = charts[0]!;
    expect(chart.setOption.mock.calls.map((c) => c[0])).toEqual([first, second]);
    unmount();
    expect(chart.dispose).toHaveBeenCalled();
  });
});
