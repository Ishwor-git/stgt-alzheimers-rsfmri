// @ts-check
import js from "@eslint/js";
import reactHooks from "eslint-plugin-react-hooks";
import globals from "globals";
import tseslint from "typescript-eslint";

// Colour values live only in src/config/palette.ts; everything else derives from it.
const COLOUR_LITERAL = "/#[0-9a-fA-F]{3,8}\\b|\\b(rgba?|hsla?|oklch|oklab|lab|lch)\\(/";

export default tseslint.config(
  { ignores: ["dist", "node_modules", "src/api/schema.d.ts"] },
  js.configs.recommended,
  ...tseslint.configs.recommended,
  {
    files: ["**/*.{ts,tsx}", "../../tests/app/frontend/**/*.{ts,tsx}"],
    languageOptions: { globals: { ...globals.browser } },
    plugins: { "react-hooks": reactHooks },
    rules: {
      ...reactHooks.configs.recommended.rules,
      "no-restricted-syntax": [
        "error",
        {
          selector: `Literal[value=${COLOUR_LITERAL}]`,
          message: "Colour literals belong in src/config/palette.ts only.",
        },
        {
          selector: `TemplateElement[value.raw=${COLOUR_LITERAL}]`,
          message: "Colour literals belong in src/config/palette.ts only.",
        },
      ],
    },
  },
  {
    files: ["src/config/palette.ts"],
    rules: { "no-restricted-syntax": "off" },
  },
  {
    files: ["*.config.{js,ts}"],
    languageOptions: { globals: { ...globals.node } },
  },
);
