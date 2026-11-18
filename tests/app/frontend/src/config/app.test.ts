import { readFileSync } from "node:fs";
import { resolve } from "node:path";

import { describe, expect, it } from "vitest";

import { appConfig, links, navItems, routes } from "@/config/app";

const REPO_ROOT = resolve(process.cwd(), "../..");

describe("app config", () => {
  it("subject label rule equals the backend's SUBJECT_LABEL_RE", () => {
    const source = readFileSync(resolve(REPO_ROOT, "app/common/constants/upload.py"), "utf8");
    const backend = /SUBJECT_LABEL_RE = re\.compile\(r"([^"]+)"\)/.exec(source)?.[1];
    expect(backend).toBeDefined();
    expect(appConfig.upload.subjectLabelPattern).toBe(backend);
  });

  it("links build paths under the configured routes", () => {
    expect(links.scan(3)).toBe(`${routes.scans}/3`);
    expect(links.prediction(4)).toBe(`${routes.predictions}/4`);
    expect(links.scans(0)).toBe(routes.scans);
    expect(links.scans(2)).toBe(`${routes.scans}?page=2`);
    expect(navItems.every((k) => k in routes)).toBe(true);
  });
});
