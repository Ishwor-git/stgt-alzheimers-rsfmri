/**
 * Component designs as data. Values are NAMES of tokens (tokens.ts) or
 * colour roles (resolved per theme); "transparent" is the only literal.
 * src/theme/cssVariables.ts turns this into --<component>-* variables.
 *
 * Entries under `variants`, `sizes` and `tones` are picked at runtime by the
 * component props, so adding one here needs no CSS change; every key must be
 * used by a component's CSS (enforced by tests).
 */
export const components = {
  focusRing: { width: "thick", offset: "thin", color: "focusRing" },
  page: { padX: "xl", padCompact: "lg", padY: "xl", gap: "xl" },
  header: {
    bg: "surface",
    text: "text",
    border: "border",
    borderWidth: "thin",
    padX: "xl",
    gap: "lg",
    fontSize: "lg",
    fontWeight: "bold",
  },
  nav: {
    gap: "xs",
    padY: "xs",
    padX: "md",
    radius: "md",
    fontSize: "sm",
    fontWeight: "medium",
    text: "textMuted",
    textActive: "onPrimarySubtle",
    bgHover: "surfaceSunken",
    bgActive: "primarySubtle",
  },
  /** Segmented control (theme toggle, brain colour mode). */
  segmented: {
    radius: "md",
    pad: "xxs",
    padY: "xxs",
    padX: "sm",
    gap: "xxs",
    fontSize: "xs",
    borderWidth: "thin",
    border: "border",
    bg: "surfaceSunken",
    bgActive: "surface",
    text: "textMuted",
    textActive: "text",
  },
  button: {
    radius: "md",
    fontWeight: "semibold",
    borderWidth: "thin",
    disabledOpacity: "0.5",
    transition: "fast",
    sizes: {
      sm: { padY: "xs", padX: "sm", fontSize: "sm", gap: "xs" },
      md: { padY: "sm", padX: "lg", fontSize: "sm", gap: "sm" },
      lg: { padY: "md", padX: "xl", fontSize: "md", gap: "sm" },
    },
    variants: {
      primary: { bg: "primary", bgHover: "primaryHover", bgActive: "primaryActive", text: "onPrimary", border: "primary" },
      secondary: { bg: "surface", bgHover: "primarySubtle", bgActive: "primarySubtle", text: "link", border: "borderStrong" },
      ghost: { bg: "transparent", bgHover: "surfaceSunken", bgActive: "border", text: "link", border: "transparent" },
      danger: { bg: "danger", bgHover: "dangerHover", bgActive: "dangerActive", text: "onDanger", border: "danger" },
    },
  },
  input: {
    radius: "md",
    padY: "sm",
    padX: "md",
    gap: "xs",
    fontSize: "sm",
    labelWeight: "medium",
    borderWidth: "thin",
    bg: "surface",
    text: "text",
    border: "borderStrong",
    borderFocus: "focusRing",
    placeholder: "textMuted",
    hintText: "textMuted",
    borderInvalid: "danger",
    errorText: "danger",
  },
  fileDrop: {
    radius: "lg",
    pad: "xxl",
    gap: "sm",
    borderWidth: "thick",
    border: "borderStrong",
    borderActive: "focusRing",
    bg: "surface",
    bgActive: "primarySubtle",
    text: "textMuted",
    textActive: "onPrimarySubtle",
    transition: "fast",
  },
  card: {
    radius: "lg",
    pad: "xl",
    gap: "md",
    bg: "surface",
    border: "border",
    borderWidth: "thin",
    shadow: "sm",
    titleSize: "lg",
  },
  badge: {
    radius: "pill",
    padY: "xxs",
    padX: "sm",
    fontSize: "xs",
    fontWeight: "semibold",
    borderWidth: "thin",
    tones: {
      queued: "info",
      running: "accent",
      done: "success",
      failed: "danger",
      neutral: "neutral",
      modelReady: "success",
      modelMissing: "warning",
      offline: "danger",
    },
  },
  table: {
    fontSize: "sm",
    cellPadY: "sm",
    cellPadX: "md",
    headerBg: "surfaceSunken",
    headerText: "textMuted",
    rowBorder: "border",
    rowHover: "surfaceSunken",
  },
  banner: {
    radius: "md",
    pad: "md",
    gap: "xs",
    fontSize: "sm",
    borderWidth: "thin",
    tones: { disclaimer: "warning", error: "danger", info: "info" },
  },
  spinner: {
    stroke: "thick",
    color: "primary",
    track: "border",
    period: "slow",
    sizes: { sm: { size: "lg" }, md: { size: "xxl" } },
  },
  pageHeader: { gap: "md", titleSize: "xxl" },
  keyValue: { gapX: "xl", gapY: "sm", fontSize: "sm", labelText: "textMuted", labelWeight: "medium" },
  chart: { sizes: { sm: { height: "chartSm" }, md: { height: "chartMd" }, lg: { height: "chartLg" } } },
  brain: {
    height: "brain",
    heightCompact: "brainCompact", // phones (viewport xs)
    radius: "lg",
    gap: "md",
    bg: "surfaceSunken",
    border: "border",
    borderWidth: "thin",
    swatchSize: "md",
    fontSize: "sm",
  },
  emptyState: {
    pad: "xxxl",
    gap: "sm",
    text: "textMuted",
    titleText: "text",
    titleSize: "lg",
    fontWeight: "semibold",
  },
} as const;

export type ButtonVariant = keyof typeof components.button.variants;
export type ButtonSize = keyof typeof components.button.sizes;
export type BadgeTone = keyof typeof components.badge.tones;
export type BannerTone = keyof typeof components.banner.tones;
export type ChartSize = keyof typeof components.chart.sizes;
export type SpinnerSize = keyof typeof components.spinner.sizes;
