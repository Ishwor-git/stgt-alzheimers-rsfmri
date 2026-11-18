import { readFileSync } from "node:fs";
import { resolve } from "node:path";

import { describe, expect, it } from "vitest";

import { text } from "@/config/text";

// Vitest runs from app/frontend
const REPO_ROOT = resolve(process.cwd(), "../..");

function strings(value: unknown, path: string, out: Array<[string, string]>) {
  if (typeof value === "string") out.push([path, value]);
  else if (value && typeof value === "object") {
    for (const [k, v] of Object.entries(value)) strings(v, `${path}.${k}`, out);
  }
  return out;
}

describe("UI text", () => {
  it("never uses diagnosis wording outside the disclaimer", () => {
    const offending = strings(text, "text", [])
      .filter(([path]) => path !== "text.disclaimerFallback")
      .filter(([, value]) => /diagnos/i.test(value));
    expect(offending).toEqual([]);
  });

  it("fallback disclaimer equals the backend DISCLAIMER", () => {
    const source = readFileSync(resolve(REPO_ROOT, "stgt_common/constants/disclaimer.py"), "utf8");
    const block = source.slice(source.indexOf("DISCLAIMER = ("));
    const body = block.slice(0, block.indexOf(")\n"));
    const disclaimer = [...body.matchAll(/"([^"]*)"/g)].map((m) => m[1]).join("");
    expect(disclaimer.length).toBeGreaterThan(50);
    expect(text.disclaimerFallback).toBe(disclaimer);
  });
});
