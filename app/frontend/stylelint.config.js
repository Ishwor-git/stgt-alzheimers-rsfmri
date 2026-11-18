// Component CSS may only use design tokens (CSS variables from src/theme):
// no colour literals, no hard-coded sizes.
/** @type {import("stylelint").Config} */
export default {
  extends: ["stylelint-config-standard"],
  rules: {
    "color-no-hex": true,
    "color-named": "never",
    "function-disallowed-list": ["rgb", "rgba", "hsl", "hsla", "oklch", "oklab", "lab", "lch", "hwb"],
    "unit-disallowed-list": ["px", "rem", "em", "pt"],
    "selector-class-pattern": "^[a-z][a-zA-Z0-9]*$",
  },
};
