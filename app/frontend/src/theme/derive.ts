/**
 * Palette -> colours. Builds an OKLCH shade scale per palette entry and
 * resolves the semantic colour roles of tokens.ts for a theme. on<Intent>
 * text is whichever of text / textInverse contrasts more with that intent.
 */
import { clampChroma, formatHex, oklch, wcagContrast } from "culori";

import { palette, SCALE_NAMES, type ScaleName } from "@/config/palette";
import {
  baseRoles,
  cap,
  INTENTS,
  intentShades,
  shadeLightness,
  type Shade,
  type ThemeName,
} from "@/config/tokens";

export type ShadeScale = Record<Shade, string>;

export function shadeScale(base: string): ShadeScale {
  const c = oklch(base);
  if (!c) throw new Error(`Invalid palette colour: ${base}`);
  const out = {} as ShadeScale;
  for (const [step, l] of Object.entries(shadeLightness)) {
    // Full chroma at mid-tones, fading towards the extremes so near-white /
    // near-black stay neutral; then clamp into the sRGB gamut.
    const fade = Math.max(0, 1 - Math.abs(l - 0.55) / 0.5);
    const shade = clampChroma({ mode: "oklch", l, c: (c.c ?? 0) * (0.15 + 0.85 * fade), h: c.h }, "oklch");
    const hex = formatHex(shade);
    if (!hex) throw new Error(`Could not format shade ${step} of ${base}`);
    out[Number(step) as Shade] = hex;
  }
  return out;
}

export const scales = Object.fromEntries(
  SCALE_NAMES.map((name) => [name, shadeScale(palette[name])]),
) as Record<ScaleName, ShadeScale>;

export function contrast(a: string, b: string): number {
  return wcagContrast(a, b);
}

/** Every semantic colour role for a theme, as hex. */
export function resolveColors(theme: ThemeName): Record<string, string> {
  const colors: Record<string, string> = {};
  for (const [role, [scale, step]] of Object.entries(baseRoles[theme])) {
    colors[role] = scales[scale][step];
  }
  const s = intentShades[theme];
  const text = colors.text;
  const textInverse = colors.textInverse;
  if (!text || !textInverse) throw new Error("tokens.ts must define text and textInverse");
  const bestText = (bg: string) => (contrast(text, bg) >= contrast(textInverse, bg) ? text : textInverse);

  for (const intent of INTENTS) {
    const scale = scales[intent];
    const Name = cap(intent);
    colors[intent] = scale[s.base];
    colors[`${intent}Hover`] = scale[s.hover];
    colors[`${intent}Active`] = scale[s.active];
    colors[`${intent}Subtle`] = scale[s.subtle];
    colors[`on${Name}Subtle`] = scale[s.onSubtle];
    colors[`on${Name}`] = bestText(scale[s.base]);
  }
  return colors;
}
