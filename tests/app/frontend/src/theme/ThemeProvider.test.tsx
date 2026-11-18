import { fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { appConfig } from "@/config/app";
import { ThemeProvider } from "@/theme/ThemeProvider";
import { useTheme } from "@/theme/useTheme";

function mockSystemDark(dark: boolean) {
  window.matchMedia = vi.fn().mockReturnValue({
    matches: dark,
    addEventListener: vi.fn(),
    removeEventListener: vi.fn(),
  });
}

function Probe() {
  const { mode, theme, setMode } = useTheme();
  return (
    <>
      <output>{`${mode}:${theme}`}</output>
      <button onClick={() => setMode("light")}>light</button>
      <button onClick={() => setMode("dark")}>dark</button>
    </>
  );
}

const renderProbe = () => render(<ThemeProvider><Probe /></ThemeProvider>);
const root = () => document.documentElement;

beforeEach(() => window.localStorage.clear());
afterEach(() => vi.restoreAllMocks());

describe("ThemeProvider", () => {
  it("follows the system preference by default", () => {
    mockSystemDark(true);
    renderProbe();
    expect(screen.getByRole("status")).toHaveTextContent("system:dark");
    expect(root().dataset.theme).toBe("dark");
    expect(root().style.getPropertyValue("--color-bg")).toMatch(/^#[0-9a-f]{6}$/);
    expect(root().style.getPropertyValue("--button-primary-bg")).toBe("var(--color-primary)");
  });

  it("switches mode, changes variables and remembers the choice", () => {
    mockSystemDark(true);
    renderProbe();
    const darkBg = root().style.getPropertyValue("--color-bg");
    fireEvent.click(screen.getByRole("button", { name: "light" }));
    expect(screen.getByRole("status")).toHaveTextContent("light:light");
    expect(root().style.getPropertyValue("--color-bg")).not.toBe(darkBg);
    expect(window.localStorage.getItem(appConfig.themeStorageKey)).toBe("light");
  });

  it("survives blocked storage", () => {
    mockSystemDark(false);
    vi.spyOn(Storage.prototype, "getItem").mockImplementation(() => {
      throw new Error("blocked");
    });
    vi.spyOn(Storage.prototype, "setItem").mockImplementation(() => {
      throw new Error("blocked");
    });
    renderProbe();
    expect(root().dataset.theme).toBe("light");
    fireEvent.click(screen.getByRole("button", { name: "dark" }));
    expect(root().dataset.theme).toBe("dark");
  });

  it("refuses use outside the provider", () => {
    vi.spyOn(console, "error").mockImplementation(() => {});
    expect(() => render(<Probe />)).toThrow(/inside <ThemeProvider>/);
  });
});
