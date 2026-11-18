import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import type { PredictionStatus } from "@/api";
import { Badge, StatusPill } from "@/components";
import { type BadgeTone, components } from "@/config/components";
import { text } from "@/config/text";

describe("Badge", () => {
  it.each(Object.keys(components.badge.tones) as BadgeTone[])("tone %s uses its tone variables", (tone) => {
    render(<Badge tone={tone}>x</Badge>);
    const style = screen.getByText("x").style;
    expect(style.getPropertyValue("--slot-bg")).toBe(`var(--badge-${tone}-bg)`);
    expect(style.getPropertyValue("--slot-text")).toBe(`var(--badge-${tone}-text)`);
    expect(style.getPropertyValue("--slot-border")).toBe(`var(--badge-${tone}-border)`);
  });
});

describe("StatusPill", () => {
  it.each(Object.keys(text.status) as PredictionStatus[])("%s shows its label in its tone", (status) => {
    render(<StatusPill status={status} />);
    const pill = screen.getByText(text.status[status]);
    expect(pill.style.getPropertyValue("--slot-bg")).toBe(`var(--badge-${status}-bg)`);
  });
});
