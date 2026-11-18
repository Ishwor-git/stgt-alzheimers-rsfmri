/**
 * Design tokens as data: which palette shade each semantic colour role uses
 * (per theme), the contrast every text/background pair must meet, and the
 * spacing / type / radius / motion scales. Components only ever reference
 * these names (through CSS variables), never raw values.
 */
import type { ScaleName } from "./palette";

/** Shade steps -> OKLCH lightness (0 = lightest, 1000 = darkest). */
export const shadeLightness = {
  0: 1,
  25: 0.985,
  50: 0.97,
  100: 0.935,
  200: 0.87,
  300: 0.78,
  400: 0.68,
  500: 0.59,
  600: 0.51,
  700: 0.43,
  800: 0.35,
  900: 0.27,
  950: 0.21,
  1000: 0.16,
} as const;
export type Shade = keyof typeof shadeLightness;
export type ShadeRef = readonly [ScaleName, Shade];
export type ThemeName = "light" | "dark";
export const THEMES: readonly ThemeName[] = ["light", "dark"];

/** Every intent gets the roles: x, xHover, xActive, xSubtle, onXSubtle, onX. */
export const INTENTS = [
  "primary",
  "secondary",
  "accent",
  "neutral",
  "success",
  "warning",
  "danger",
  "info",
] as const satisfies readonly ScaleName[];
export type Intent = (typeof INTENTS)[number];

export const intentShades: Record<
  ThemeName,
  Record<"base" | "hover" | "active" | "subtle" | "onSubtle", Shade>
> = {
  light: { base: 600, hover: 700, active: 800, subtle: 100, onSubtle: 800 },
  dark: { base: 400, hover: 300, active: 200, subtle: 900, onSubtle: 200 },
};

/** Surface and text roles. on<Intent> text is chosen automatically for contrast. */
export const baseRoles: Record<ThemeName, Record<string, ShadeRef>> = {
  light: {
    bg: ["neutral", 50],
    surface: ["neutral", 0],
    surfaceRaised: ["neutral", 0],
    surfaceSunken: ["neutral", 100],
    border: ["neutral", 200],
    borderStrong: ["neutral", 500],
    text: ["neutral", 950],
    textMuted: ["neutral", 600],
    textInverse: ["neutral", 0],
    link: ["primary", 600],
    focusRing: ["primary", 500],
    shadow: ["neutral", 1000],
  },
  dark: {
    bg: ["neutral", 950],
    surface: ["neutral", 900],
    surfaceRaised: ["neutral", 800],
    surfaceSunken: ["neutral", 1000],
    border: ["neutral", 700],
    borderStrong: ["neutral", 500],
    text: ["neutral", 50],
    textMuted: ["neutral", 300],
    textInverse: ["neutral", 1000],
    link: ["primary", 300],
    focusRing: ["primary", 400],
    shadow: ["neutral", 1000],
  },
};

export function cap(s: string): string {
  return s.charAt(0).toUpperCase() + s.slice(1);
}

/** [foreground, background, minimum WCAG ratio]; enforced by tests in both themes. */
export const contrastPairs: ReadonlyArray<readonly [string, string, number]> = [
  ["text", "bg", 7],
  ["text", "surface", 7],
  ["textMuted", "surface", 4.5],
  ["textMuted", "bg", 4.5],
  ["link", "surface", 4.5],
  ["focusRing", "bg", 3],
  ["borderStrong", "surface", 3],
  ["textMuted", "surfaceSunken", 4.5],
  ["danger", "surface", 4.5],
  ...INTENTS.flatMap((i) => [
    [`on${cap(i)}`, i, 4.5] as const,
    [`on${cap(i)}Subtle`, `${i}Subtle`, 4.5] as const,
  ]),
];

export const space = {
  none: "0",
  xxs: "0.125rem",
  xs: "0.25rem",
  sm: "0.5rem",
  md: "0.75rem",
  lg: "1rem",
  xl: "1.5rem",
  xxl: "2rem",
  xxxl: "3rem",
} as const;
export const radius = { none: "0", sm: "0.25rem", md: "0.5rem", lg: "0.75rem", pill: "999rem" } as const;
export const borderWidth = { thin: "0.0625rem", thick: "0.125rem" } as const;
export const font = {
  body: 'system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif',
  heading: 'system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif',
  mono: 'ui-monospace, "SFMono-Regular", Menlo, Consolas, monospace',
} as const;
export const fontSize = {
  xs: "0.75rem",
  sm: "0.875rem",
  md: "1rem",
  lg: "1.125rem",
  xl: "1.375rem",
  xxl: "1.75rem",
} as const;
export const fontWeight = { regular: "400", medium: "500", semibold: "600", bold: "700" } as const;
export const lineHeight = { tight: "1.25", normal: "1.5" } as const;
/** Shadows: offset/blur here; colour = the `shadow` role at this opacity per theme. */
export const shadow = {
  sm: { y: "0.0625rem", blur: "0.125rem", alpha: { light: 0.08, dark: 0.4 } },
  md: { y: "0.25rem", blur: "0.75rem", alpha: { light: 0.1, dark: 0.5 } },
} as const;
export const duration = { fast: "120ms", normal: "200ms", slow: "800ms" } as const;
export const zIndex = { header: "10", overlay: "50" } as const;
export const layout = {
  maxWidth: "75rem",
  headerHeight: "3.5rem",
  colMin: "16rem",
  chartSm: "12rem",
  chartMd: "18rem",
  chartLg: "40rem",
  brain: "32rem",
  brainCompact: "20rem",
} as const;
/**
 * Viewport min-widths (px). CSS media queries cannot read variables, so
 * ViewportProvider sets <html data-viewport="xs|sm|md|lg"> from these and CSS
 * targets :root[data-viewport="xs"] etc. Below the smallest one is "xs".
 */
export const breakpoints = { sm: 640, md: 900, lg: 1200 } as const;
