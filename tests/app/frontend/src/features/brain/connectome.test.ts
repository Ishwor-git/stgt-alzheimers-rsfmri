import { describe, expect, it } from "vitest";

import { brain } from "@/config/brain";
import { NETWORK_ORDER } from "@/features/atlas/networks";
import { IMPORTANCE_CMAP, NETWORK_CMAP, rampColormap, backColor } from "@/features/brain/colormaps";
import { buildConnectome } from "@/features/brain/connectome";

import { atlas } from "../../pages/apiFixtures";

const all = new Set(NETWORK_ORDER);
const connections = [
  { roi1: "LH_Default_pCunPCC_1", roi2: "HIP-rh", importance: 1 },
  { roi1: "LH_Vis_1", roi2: "HIP-rh", importance: 0.5 },
];

describe("buildConnectome", () => {
  it("places one node per ROI at its MNI centroid, sized by importance", () => {
    const c = buildConnectome({ atlas, roiImportance: [0.1, 1, 0.8, 0], connections, colorBy: "importance", networks: all });
    expect(c.nodes).toHaveLength(4);
    expect(c.nodes[1]).toMatchObject({ name: "LH_Default_pCunPCC_1", x: -5, y: -55, z: 30, colorValue: 1 });
    expect(c.nodes[1]!.sizeValue).toBe(brain.nodeSizeMm.max);
    expect(c.nodes[3]!.sizeValue).toBe(brain.nodeSizeMm.min);
    expect(c.nodeColormap).toBe(IMPORTANCE_CMAP);
    expect(c.edges).toEqual([
      { first: 1, second: 2, colorValue: 1 },
      { first: 0, second: 2, colorValue: 0.5 },
    ]);
    expect(c.edgeScale).toBe(brain.edgeWidthMm);
  });

  it("colours by network index and hides filtered networks with their edges", () => {
    const c = buildConnectome({
      atlas,
      roiImportance: [0.1, 1, 0.8, 0],
      connections,
      colorBy: "network",
      networks: new Set(["Default", "Subcortex"]),
    });
    expect(c.nodes.map((n) => n.name)).toEqual(["LH_Default_pCunPCC_1", "HIP-rh", "RH_Default_PFC_1"]);
    expect(c.nodes[0]!.colorValue).toBe(NETWORK_ORDER.indexOf("Default"));
    expect(c.nodeColormap).toBe(NETWORK_CMAP);
    expect(c.nodeMaxColor).toBe(NETWORK_ORDER.length - 1);
    expect(c.edges).toEqual([{ first: 0, second: 1, colorValue: 1 }]);
  });

  it("clamps bad importance values", () => {
    const c = buildConnectome({ atlas, roiImportance: [Number.NaN, 2, -1], connections: [], colorBy: "importance", networks: all });
    expect(c.nodes.map((n) => n.colorValue)).toEqual([0, 1, 0, 0]);
  });
});

describe("colormaps", () => {
  it("spreads stops over 0..255 with opaque channels", () => {
    const cmap = rampColormap(["#000000", "#ffffff"]); // eslint-disable-line no-restricted-syntax
    expect(cmap).toEqual({ R: [0, 255], G: [0, 255], B: [0, 255], A: [255, 255], I: [0, 255] });
  });

  it("converts a background colour to 0..1 RGBA", () => {
    expect(backColor("#ffffff")).toEqual([1, 1, 1, 1]); // eslint-disable-line no-restricted-syntax
  });
});
