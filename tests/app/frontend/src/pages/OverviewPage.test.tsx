import { screen, within } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { appConfig, links } from "@/config/app";
import { text } from "@/config/text";
import { formatId } from "@/utils/format";

import { health, scan } from "./apiFixtures";
import { mockApi, renderApp } from "./renderApp";

afterEach(() => vi.unstubAllGlobals());

const FIRST_PAGE = `GET /scans?limit=${appConfig.pageSize}&offset=0`;

describe("OverviewPage", () => {
  it("shows the model card and the most recent scans", async () => {
    const many = Array.from({ length: appConfig.recentScans + 3 }, (_, i) => scan(100 - i));
    mockApi({ "GET /health": health(true), [FIRST_PAGE]: many });
    renderApp("/");
    expect(screen.getByRole("heading", { level: 1, name: text.overview.title })).toBeInTheDocument();
    const model = await screen.findByRole("region", { name: text.overview.modelTitle });
    expect(within(model).getByText("abc123def456")).toBeInTheDocument();
    expect(within(model).getByText(text.overview.modelReady)).toBeInTheDocument();
    const table = await screen.findByRole("table", { name: text.overview.recentTitle });
    expect(within(table).getAllByRole("row")).toHaveLength(appConfig.recentScans + 1);
    expect(within(table).getByRole("link", { name: formatId(100) })).toHaveAttribute("href", links.scan(100));
  });

  it("explains a missing model and offers an upload when there are no scans", async () => {
    mockApi({ "GET /health": health(false), [FIRST_PAGE]: [] });
    renderApp("/");
    expect(await screen.findByText(text.errors.noModel)).toBeInTheDocument();
    expect(await screen.findByText(text.overview.noScansTitle)).toBeInTheDocument();
    expect(screen.getAllByRole("link", { name: text.overview.uploadAction }).length).toBeGreaterThan(0);
  });
});
