import { fileURLToPath, URL } from "node:url";

import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

import pkg from "./package.json" with { type: "json" };

export const srcDir = fileURLToPath(new URL("./src", import.meta.url));

// Tests live in <repo>/tests/app/frontend, outside this folder's node_modules:
// dedupe makes every dependency resolve from here regardless of the importer.
export const allDependencies = [
  ...Object.keys(pkg.dependencies),
  ...Object.keys(pkg.devDependencies),
];

export default defineConfig({
  plugins: [react()],
  resolve: {
    alias: { "@": srcDir },
    dedupe: allDependencies,
  },
  server: {
    port: 5173,
    proxy: {
      // Dev only: the backend runs on :8000 (uvicorn app.backend.main:app)
      "/api": "http://localhost:8000",
    },
  },
});
