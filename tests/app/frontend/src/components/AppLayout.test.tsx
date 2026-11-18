import { fireEvent, render, screen, within } from "@testing-library/react";
import { Link, MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it } from "vitest";

import { AppLayout } from "@/components";
import { navItems, routes } from "@/config/app";
import { text } from "@/config/text";
import { ThemeProvider } from "@/theme/ThemeProvider";

function renderAt(path: string, disclaimer?: string) {
  return render(
    <ThemeProvider>
      <MemoryRouter initialEntries={[path]}>
        <AppLayout status={<span>model ok</span>} disclaimer={disclaimer}>
          <p>page body</p>
        </AppLayout>
      </MemoryRouter>
    </ThemeProvider>,
  );
}

beforeEach(() => window.localStorage.clear());

describe("AppLayout", () => {
  it("always shows the disclaimer, falling back to the local copy", () => {
    renderAt("/");
    expect(screen.getByRole("note")).toHaveTextContent(text.disclaimerFallback);
  });

  it("shows the backend disclaimer when given", () => {
    renderAt("/", "Backend disclaimer text");
    expect(screen.getByRole("note")).toHaveTextContent("Backend disclaimer text");
  });

  it("renders nav from config and marks the active link", () => {
    renderAt(`${routes.scans}/42`);
    const nav = screen.getByRole("navigation", { name: text.nav.label });
    const links = within(nav).getAllByRole("link");
    expect(links.map((l) => l.textContent)).toEqual(navItems.map((k) => text.nav[k]));
    expect(within(nav).getByRole("link", { name: text.nav.scans })).toHaveAttribute("aria-current", "page");
    expect(within(nav).getByRole("link", { name: text.nav.overview })).not.toHaveAttribute("aria-current");
  });

  it("renders the status slot, main content and skip link", () => {
    renderAt("/");
    expect(screen.getByText("model ok")).toBeInTheDocument();
    expect(screen.getByRole("main")).toHaveTextContent("page body");
    expect(screen.getByRole("link", { name: text.layout.skipToContent })).toHaveAttribute("href", "#main");
  });

  it("moves focus to main after navigation, not on first load", () => {
    render(
      <ThemeProvider>
        <MemoryRouter initialEntries={["/"]}>
          <AppLayout>
            <Link to={routes.scans}>go</Link>
          </AppLayout>
        </MemoryRouter>
      </ThemeProvider>,
    );
    const main = screen.getByRole("main");
    expect(main).not.toHaveFocus();
    fireEvent.click(screen.getByRole("link", { name: "go" }));
    expect(main).toHaveFocus();
  });

  it("theme toggle switches the applied theme", () => {
    renderAt("/");
    const group = screen.getByRole("group", { name: text.theme.label });
    fireEvent.click(within(group).getByRole("button", { name: text.theme.dark }));
    expect(document.documentElement.dataset.theme).toBe("dark");
    expect(within(group).getByRole("button", { name: text.theme.dark })).toHaveAttribute("aria-pressed", "true");
    fireEvent.click(within(group).getByRole("button", { name: text.theme.light }));
    expect(document.documentElement.dataset.theme).toBe("light");
  });
});
