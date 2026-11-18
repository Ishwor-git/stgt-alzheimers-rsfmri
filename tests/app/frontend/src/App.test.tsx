import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { App } from "@/App";
import { text } from "@/config/text";

describe("App", () => {
  it("renders inside the theme provider", () => {
    render(<App />);
    expect(screen.getByRole("heading", { name: text.appName })).toBeInTheDocument();
    expect(document.documentElement.dataset.theme).toMatch(/^(light|dark)$/);
  });
});
