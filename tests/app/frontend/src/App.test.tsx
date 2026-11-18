import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { App } from "@/App";
import { text } from "@/config/text";

describe("App", () => {
  it("renders the layout inside the theme and viewport providers", () => {
    render(<App />);
    expect(screen.getByText(text.appName)).toBeInTheDocument();
    expect(screen.getByRole("note")).toHaveTextContent(text.disclaimerFallback);
    expect(screen.getByRole("heading", { level: 1 })).toBeInTheDocument();
    expect(document.documentElement.dataset.theme).toMatch(/^(light|dark)$/);
    expect(document.documentElement.dataset.viewport).toMatch(/^(xs|sm|md|lg)$/);
  });
});
