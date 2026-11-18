import { describe, expect, it } from "vitest";

import { palette } from "@/config/palette";
import { THEMES } from "@/config/tokens";
import { chartLook, remToPx } from "@/features/charts/chartLook";

describe("chartLook", () => {
  it.each(THEMES)("resolves every colour role to hex in the %s theme", (theme) => {
    const look = chartLook(theme);
    for (const [key, value] of Object.entries(look)) {
      if (typeof value === "string" && key !== "fontFamily") expect(value, key).toMatch(/^#[0-9a-f]{6}$/i);
    }
    expect(look.importance).toEqual(palette.importance);
    expect(look.fontSize).toBeGreaterThan(0);
  });

  it("differs between themes", () => {
    expect(chartLook("light").text).not.toBe(chartLook("dark").text);
  });

  it("converts rem to px", () => {
    expect(remToPx("0.75rem", 16)).toBe(12);
  });
});
