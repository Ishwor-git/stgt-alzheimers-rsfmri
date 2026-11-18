/**
 * Colour palette: THE ONLY FILE WITH COLOUR VALUES.
 * Every colour in the app (both themes, components, charts, brain view) is
 * derived from these entries by src/theme/derive.ts. Change a value here and
 * everything follows; the tests re-check contrast in both themes.
 */
export const SCALE_NAMES = [
  "primary",
  "secondary",
  "accent",
  "neutral",
  "success",
  "warning",
  "danger",
  "info",
] as const;
export type ScaleName = (typeof SCALE_NAMES)[number];

export const palette = {
  primary: "#2F5D8C", // deep blue: main actions, links, focus ring
  secondary: "#2F8582", // teal: secondary emphasis
  accent: "#C27C2C", // amber: running jobs, highlights
  neutral: "#5B6675", // slate: backgrounds, surfaces, text, borders, shadows
  success: "#2E7D4F",
  warning: "#B7791F",
  danger: "#B83A32",
  info: "#2F78B5",

  /** Sequential map for importance in [0, 1], low -> high. */
  importance: ["#FFF5EB", "#FDBE85", "#E6550D", "#7F2704"],
  /** GB-IG sign: positive supports the explained class, negative opposes it. */
  direction: { supports: "#B2182B", opposes: "#2166AC" },
  /** Yeo-7 network colours (the Schaefer convention) + subcortex. */
  networks: {
    Vis: "#781286",
    SomMot: "#4682B4",
    DorsAttn: "#00760E",
    SalVentAttn: "#C43AFA",
    Limbic: "#DCF8A4",
    Cont: "#E69422",
    Default: "#CD3E4E",
    Subcortex: "#8C6D46",
  },
} as const satisfies Record<ScaleName, string> & Record<string, unknown>;
