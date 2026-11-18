import { describe, expect, it } from "vitest";

import { chartLook } from "@/features/charts/chartLook";
import { probabilityOption } from "@/features/charts/probabilityOption";
import { roiWindowHeatmapOption } from "@/features/charts/roiWindowHeatmapOption";
import { windowImportanceOption } from "@/features/charts/windowImportanceOption";

import { atlas, explanation } from "../../pages/apiFixtures";

const look = chartLook("light");

// Options are plain objects; read them loosely in tests.
type Loose = Record<string, any>; // eslint-disable-line @typescript-eslint/no-explicit-any

describe("probabilityOption", () => {
  it("highlights the predicted class and keeps backend order", () => {
    const option = probabilityOption(look, { NC: 0.2, MCI: 0.5, AD: 0.3 }, "MCI") as Loose;
    expect(option.yAxis.data).toEqual(["NC", "MCI", "AD"]);
    const colors = option.series[0].data.map((d: Loose) => d.itemStyle.color);
    expect(colors).toEqual([look.other, look.predicted, look.other]);
    expect(option.aria.enabled).toBe(true);
  });
});

describe("windowImportanceOption", () => {
  it("has one bar per window labelled by start time", () => {
    const option = windowImportanceOption(look, explanation()) as Loose;
    expect(option.xAxis.data).toEqual(["0 s", "15 s", "30 s"]);
    expect(option.series[0].data).toEqual([0.3, 1, 0.6]);
    expect(option.tooltip.formatter([{ dataIndex: 1, value: 1 }])).toBe("15 s – 1 min 45 s: 1.00");
  });
});

describe("roiWindowHeatmapOption", () => {
  it("groups ROI rows by network and labels each group once", () => {
    const option = roiWindowHeatmapOption(look, explanation(), atlas) as Loose;
    expect(option.yAxis.data).toEqual(["LH_Vis_1", "LH_Default_pCunPCC_1", "RH_Default_PFC_1", "HIP-rh"]);
    const labels = [0, 1, 2, 3].map((i) => option.yAxis.axisLabel.formatter("", i));
    expect(labels).toEqual(["Visual", "Default Mode", "", "Subcortex"]);
    expect(option.series[0].data).toHaveLength(4 * 3);
    expect(option.series[0].data).toContainEqual([1, 1, 1]);
    expect(option.visualMap.inRange.color).toEqual([...look.importance]);
  });
});
