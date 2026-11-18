/**
 * Component designs as data. Values are NAMES of tokens (tokens.ts) or
 * colour roles (resolved per theme); "transparent" is the only literal.
 * src/theme/cssVariables.ts turns this into --<component>-* variables.
 */
export const components = {
  focusRing: { width: "thick", offset: "thin", color: "focusRing" },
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
    fontSize: "sm",
    borderWidth: "thin",
    bg: "surface",
    text: "text",
    border: "borderStrong",
    borderFocus: "focusRing",
    placeholder: "textMuted",
    borderInvalid: "danger",
  },
  card: { radius: "lg", pad: "xl", bg: "surface", border: "border", borderWidth: "thin", shadow: "sm" },
  badge: {
    radius: "pill",
    padY: "xxs",
    padX: "sm",
    fontSize: "xs",
    fontWeight: "semibold",
    tones: { queued: "info", running: "accent", done: "success", failed: "danger", neutral: "neutral" },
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
    fontSize: "sm",
    tones: { disclaimer: "warning", error: "danger", info: "info" },
  },
} as const;
