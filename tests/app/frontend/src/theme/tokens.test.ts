import { describe, expect, it } from "vitest";

import { contrastPairs, THEMES } from "@/config/tokens";
import { buildCssVariables } from "@/theme/cssVariables";
import { contrast, resolveColors } from "@/theme/derive";

describe.each(THEMES)("%s theme", (theme) => {
  const colors = resolveColors(theme);

  it("resolves every colour role to hex", () => {
    for (const [role, hex] of Object.entries(colors)) {
      expect(hex, role).toMatch(/^#[0-9a-f]{6}$/);
    }
  });

  it.each(contrastPairs.map(([fg, bg, min]) => [`${fg} on ${bg}`, fg, bg, min] as const))(
    "%s meets its minimum contrast",
    (_label, fg, bg, min) => {
      expect(colors[fg], fg).toBeDefined();
      expect(colors[bg], bg).toBeDefined();
      expect(contrast(colors[fg]!, colors[bg]!)).toBeGreaterThanOrEqual(min);
    },
  );

  it("builds CSS variables whose references all exist", () => {
    const vars = buildCssVariables(theme);
    for (const [name, value] of Object.entries(vars)) {
      expect(value, name).not.toMatch(/undefined|NaN/);
      for (const match of value.matchAll(/var\((--[a-z0-9-]+)\)/g)) {
        expect(vars, `${name} -> ${match[1]}`).toHaveProperty([match[1]!]);
      }
    }
    expect(vars["--button-primary-bg"]).toBe("var(--color-primary)");
    expect(vars["--badge-done-bg"]).toBe("var(--color-success-subtle)");
  });
});
