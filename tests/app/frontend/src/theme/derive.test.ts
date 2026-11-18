import { describe, expect, it } from "vitest";

import { SCALE_NAMES } from "@/config/palette";
import { shadeLightness } from "@/config/tokens";
import { contrast, scales, shadeScale } from "@/theme/derive";

const STEPS = Object.keys(shadeLightness).map(Number).sort((a, b) => a - b);
const LIGHTEST = scales.neutral[0];

describe("shadeScale", () => {
  it.each(SCALE_NAMES)("%s: valid hex shades getting darker with each step", (name) => {
    const scale = scales[name];
    const ratios = STEPS.map((step) => {
      const hex = scale[step as keyof typeof scale];
      expect(hex).toMatch(/^#[0-9a-f]{6}$/);
      return contrast(hex, LIGHTEST);
    });
    for (let i = 1; i < ratios.length; i++) expect(ratios[i]).toBeGreaterThan(ratios[i - 1]!);
  });

  it("rejects an invalid colour", () => {
    expect(() => shadeScale("not-a-colour")).toThrow(/Invalid palette colour/);
  });
});
