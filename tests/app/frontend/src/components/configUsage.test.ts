/**
 * Every entry in components.ts must reach the screen: plain keys as
 * var(--<component>-<key>) somewhere in the CSS, and variant/size/tone keys
 * as var(--slot-<key>) in that component's own CSS module.
 */
import { existsSync, readdirSync, readFileSync } from "node:fs";
import { join, resolve } from "node:path";

import { describe, expect, it } from "vitest";

import { components } from "@/config/components";
import { cap } from "@/config/tokens";
import { kebab, TONE_SLOTS } from "@/theme/cssVariables";

const SRC = resolve(process.cwd(), "src");
const GROUPS = new Set(["variants", "sizes"]);

function cssFiles(dir: string): string[] {
  return readdirSync(dir, { withFileTypes: true }).flatMap((e) => {
    const path = join(dir, e.name);
    if (e.isDirectory()) return cssFiles(path);
    return e.name.endsWith(".css") ? [path] : [];
  });
}
const allCss = cssFiles(SRC)
  .map((f) => readFileSync(f, "utf8"))
  .join("\n");

function moduleCss(component: string): string {
  const name = cap(component);
  const path = join(SRC, "components", name, `${name}.module.css`);
  return existsSync(path) ? readFileSync(path, "utf8") : "";
}

const cases: Array<[string, string, string]> = [];
for (const [component, spec] of Object.entries(components)) {
  for (const [key, value] of Object.entries(spec)) {
    if (GROUPS.has(key)) {
      const slotKeys = new Set(Object.values(value as object).flatMap((entry) => Object.keys(entry)));
      for (const k of slotKeys) cases.push([`${component}.${key}.*.${k}`, component, `var(--slot-${kebab(k)})`]);
    } else if (key === "tones") {
      for (const slot of TONE_SLOTS) cases.push([`${component}.tones.*.${slot}`, component, `var(--slot-${slot})`]);
    } else {
      cases.push([`${component}.${key}`, "", `var(--${kebab(component)}-${kebab(key)})`]);
    }
  }
}

describe("components.ts usage", () => {
  it.each(cases)("%s is used by CSS", (_label, component, needle) => {
    const css = component ? moduleCss(component) : allCss;
    expect(css, needle).toContain(needle);
  });
});
