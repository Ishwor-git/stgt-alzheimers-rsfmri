import { render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { App } from "@/App";
import { text } from "@/config/text";

afterEach(() => vi.unstubAllGlobals());

describe("App", () => {
  it("renders the overview inside all providers", async () => {
    vi.stubGlobal("fetch", vi.fn(async () => Promise.reject(new TypeError("offline"))));
    render(<App />);
    expect(screen.getByText(text.appName)).toBeInTheDocument();
    expect(screen.getByRole("note")).toHaveTextContent(text.disclaimerFallback);
    expect(screen.getByRole("heading", { level: 1, name: text.overview.title })).toBeInTheDocument();
    expect(document.documentElement.dataset.theme).toMatch(/^(light|dark)$/);
    expect(document.documentElement.dataset.viewport).toMatch(/^(xs|sm|md|lg)$/);
  });
});
