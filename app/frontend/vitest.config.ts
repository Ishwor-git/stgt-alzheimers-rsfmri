import { fileURLToPath, URL } from "node:url";

import { defineConfig, mergeConfig } from "vitest/config";

import viteConfig from "./vite.config.ts";

const testsDir = fileURLToPath(new URL("../../tests/app/frontend", import.meta.url));

export default mergeConfig(
  viteConfig,
  defineConfig({
    server: { fs: { allow: [".", testsDir] } },
    test: {
      dir: testsDir,
      include: ["**/*.test.{ts,tsx}"],
      environment: "jsdom",
      setupFiles: [`${testsDir}/setup.ts`],
      css: { modules: { classNameStrategy: "non-scoped" } },
    },
  }),
);
