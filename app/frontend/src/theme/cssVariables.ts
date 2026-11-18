/**
 * Config -> CSS custom properties for one theme. Components read only these
 * variables. Component entries are references (var(--...)) to colour roles
 * and scale tokens; an unknown name throws so config typos fail loudly.
 */
import { formatRgb, rgb } from "culori";

import { components } from "@/config/components";
import { palette } from "@/config/palette";
import {
  borderWidth,
  cap,
  duration,
  font,
  fontSize,
  fontWeight,
  layout,
  lineHeight,
  radius,
  shadow,
  space,
  type ThemeName,
  zIndex,
} from "@/config/tokens";

import { resolveColors } from "./derive";

export type CssVariables = Record<string, string>;

export function kebab(name: string): string {
  return name.replace(/([a-z0-9])([A-Z])/g, "$1-$2").toLowerCase();
}

const SCALES = {
  space,
  radius,
  border: borderWidth,
  font,
  "font-size": fontSize,
  "font-weight": fontWeight,
  "line-height": lineHeight,
  duration,
  z: zIndex,
  layout,
} as const;

/** Which token family each component key refers to. */
const KEY_KIND: Record<string, keyof typeof SCALES | "color" | "shadow" | "raw"> = {
  radius: "radius",
  padY: "space",
  padX: "space",
  pad: "space",
  gap: "space",
  cellPadY: "space",
  cellPadX: "space",
  fontSize: "font-size",
  fontWeight: "font-weight",
  borderWidth: "border",
  width: "border",
  offset: "border",
  transition: "duration",
  shadow: "shadow",
  disabledOpacity: "raw",
  bg: "color",
  bgHover: "color",
  bgActive: "color",
  text: "color",
  border: "color",
  borderFocus: "color",
  borderInvalid: "color",
  placeholder: "color",
  color: "color",
  headerBg: "color",
  headerText: "color",
  rowBorder: "color",
  rowHover: "color",
  textActive: "color",
  borderActive: "color",
  track: "color",
  titleText: "color",
  hintText: "color",
  errorText: "color",
  size: "space",
  padCompact: "space",
  stroke: "border",
  period: "duration",
  titleSize: "font-size",
  labelWeight: "font-weight",
  labelText: "color",
  gapX: "space",
  gapY: "space",
  height: "layout",
  heightCompact: "layout",
  swatchSize: "space",
};

/** Slots every tone (badge/banner tones) provides: --<component>-<tone>-<slot>. */
export const TONE_SLOTS = ["bg", "text", "border"] as const;

/** Grouping keys that organise config but do not appear in variable names. */
const GROUP_KEYS = new Set(["variants", "sizes"]);

function withAlpha(hex: string, alpha: number): string {
  const c = rgb(hex);
  if (!c) throw new Error(`Invalid colour ${hex}`);
  return formatRgb({ ...c, alpha });
}

export function buildCssVariables(theme: ThemeName): CssVariables {
  const vars: CssVariables = {};
  const colors = resolveColors(theme);

  for (const [role, value] of Object.entries(colors)) vars[`--color-${kebab(role)}`] = value;
  for (const [net, value] of Object.entries(palette.networks)) vars[`--color-network-${kebab(net)}`] = value;
  palette.importance.forEach((value, i) => (vars[`--color-importance-${i}`] = value));
  vars["--color-supports"] = palette.direction.supports;
  vars["--color-opposes"] = palette.direction.opposes;

  for (const [family, scale] of Object.entries(SCALES)) {
    for (const [name, value] of Object.entries(scale)) vars[`--${family}-${kebab(name)}`] = value;
  }
  const shadowColor = colors.shadow;
  if (!shadowColor) throw new Error("tokens.ts must define a shadow role");
  for (const [name, s] of Object.entries(shadow)) {
    vars[`--shadow-${name}`] = `0 ${s.y} ${s.blur} ${withAlpha(shadowColor, s.alpha[theme])}`;
  }

  const ref = (kind: string, value: string, where: string): string => {
    if (kind === "raw") return value;
    if (kind === "color") {
      if (value === "transparent") return value;
      if (!(value in colors)) throw new Error(`${where}: unknown colour role "${value}"`);
      return `var(--color-${kebab(value)})`;
    }
    if (kind === "shadow") {
      if (!(value in shadow)) throw new Error(`${where}: unknown shadow "${value}"`);
      return `var(--shadow-${value})`;
    }
    const scale = SCALES[kind as keyof typeof SCALES];
    if (!(value in scale)) throw new Error(`${where}: unknown ${kind} token "${value}"`);
    return `var(--${kind}-${kebab(value)})`;
  };

  const flatten = (prefix: string, obj: Record<string, unknown>) => {
    for (const [key, value] of Object.entries(obj)) {
      const name = `${prefix}-${kebab(key)}`;
      if (GROUP_KEYS.has(key)) {
        flatten(prefix, value as Record<string, unknown>);
      } else if (key === "tones") {
        for (const [tone, intent] of Object.entries(value as Record<string, string>)) {
          const roles: Record<(typeof TONE_SLOTS)[number], string> = {
            bg: `${intent}Subtle`,
            text: `on${cap(intent)}Subtle`,
            border: intent,
          };
          for (const slot of TONE_SLOTS) vars[`${prefix}-${tone}-${slot}`] = ref("color", roles[slot], `${name}.${tone}`);
        }
      } else if (typeof value === "object" && value !== null) {
        flatten(name, value as Record<string, unknown>);
      } else {
        const kind = KEY_KIND[key];
        if (!kind) throw new Error(`${name}: no token kind for key "${key}" (add it to KEY_KIND)`);
        vars[name] = ref(kind, String(value), name);
      }
    }
  };
  for (const [component, spec] of Object.entries(components)) {
    flatten(`--${kebab(component)}`, spec as Record<string, unknown>);
  }
  return vars;
}
