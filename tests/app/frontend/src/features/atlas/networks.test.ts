import { describe, expect, it } from "vitest";

import { NETWORK_ORDER, networkIndex, networkNames, orderByNetwork } from "@/features/atlas/networks";

import { atlas } from "../../pages/apiFixtures";

describe("networks", () => {
  it("covers the Schaefer-7 networks plus subcortex", () => {
    expect(NETWORK_ORDER).toEqual(["Vis", "SomMot", "DorsAttn", "SalVentAttn", "Limbic", "Cont", "Default", "Subcortex"]);
    expect(networkIndex("Unknown")).toBe(NETWORK_ORDER.length);
  });

  it("orders ROIs by network, then atlas index", () => {
    expect(orderByNetwork(atlas).map((r) => r.index)).toEqual([0, 1, 3, 2]);
    expect(networkNames(atlas).get("Default")).toBe("Default Mode");
  });
});
