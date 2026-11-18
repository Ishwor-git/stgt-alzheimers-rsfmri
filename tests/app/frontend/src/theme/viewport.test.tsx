import { act, render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { breakpoints } from "@/config/tokens";
import { viewportFor } from "@/theme/viewport";
import { ViewportProvider } from "@/theme/ViewportProvider";
import { useViewport } from "@/theme/useViewport";

function Probe() {
  return <output>{useViewport()}</output>;
}

function resizeTo(width: number) {
  act(() => {
    window.innerWidth = width;
    window.dispatchEvent(new Event("resize"));
  });
}

describe("viewportFor", () => {
  it("maps widths to breakpoint names at each boundary", () => {
    expect(viewportFor(0)).toBe("xs");
    expect(viewportFor(breakpoints.sm - 1)).toBe("xs");
    expect(viewportFor(breakpoints.sm)).toBe("sm");
    expect(viewportFor(breakpoints.md - 1)).toBe("sm");
    expect(viewportFor(breakpoints.md)).toBe("md");
    expect(viewportFor(breakpoints.lg)).toBe("lg");
    expect(viewportFor(breakpoints.lg * 3)).toBe("lg");
  });
});

describe("ViewportProvider", () => {
  it("sets data-viewport on <html> and follows resizes", () => {
    resizeTo(breakpoints.sm - 1);
    render(
      <ViewportProvider>
        <Probe />
      </ViewportProvider>,
    );
    expect(screen.getByRole("status")).toHaveTextContent("xs");
    expect(document.documentElement.dataset.viewport).toBe("xs");
    resizeTo(breakpoints.lg);
    expect(screen.getByRole("status")).toHaveTextContent("lg");
    expect(document.documentElement.dataset.viewport).toBe("lg");
  });

  it("useViewport refuses to run outside the provider", () => {
    expect(() => render(<Probe />)).toThrow(/ViewportProvider/);
  });
});
