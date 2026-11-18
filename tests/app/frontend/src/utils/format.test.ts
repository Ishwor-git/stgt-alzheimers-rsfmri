import { describe, expect, it } from "vitest";

import { text } from "@/config/text";
import { formatDateTime, formatPercent, formatPrecise, formatScore, formatSeconds, orNone } from "@/utils/format";

describe("format", () => {
  it("seconds", () => {
    expect(formatSeconds(2.5)).toBe("2.5 s");
    expect(formatSeconds(45)).toBe("45 s");
    expect(formatSeconds(420)).toBe("7 min 0 s");
    expect(formatSeconds(105)).toBe("1 min 45 s");
    expect(formatSeconds(null)).toBe(text.common.none);
  });

  it("numbers", () => {
    expect(formatPercent(0.5123)).toMatch(/51[.,]2/);
    expect(formatScore(0.876)).toBe("0.88");
    expect(formatPrecise(0.000123456)).toBe("0.000123");
    expect(orNone("")).toBe(text.common.none);
    expect(orNone(0)).toBe("0");
  });

  it("dates", () => {
    expect(formatDateTime("2026-11-18T10:00:00Z")).toMatch(/2026/);
    expect(formatDateTime("not a date")).toBe(text.common.none);
    expect(formatDateTime(null)).toBe(text.common.none);
  });
});
