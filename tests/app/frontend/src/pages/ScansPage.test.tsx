import { fireEvent, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { appConfig } from "@/config/app";
import { text } from "@/config/text";
import { formatId } from "@/utils/format";

import { health, scan } from "./apiFixtures";
import { mockApi, renderApp } from "./renderApp";

afterEach(() => vi.unstubAllGlobals());

const page = (n: number) => `GET /scans?limit=${appConfig.pageSize}&offset=${n * appConfig.pageSize}`;
const full = Array.from({ length: appConfig.pageSize }, (_, i) => scan(500 - i));

describe("ScansPage", () => {
  it("pages through the history with Previous/Next", async () => {
    mockApi({ "GET /health": health(), [page(0)]: full, [page(1)]: [scan(1, null)] });
    renderApp("/scans");
    expect(await screen.findByRole("link", { name: formatId(500) })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: text.common.previous })).toBeDisabled();

    fireEvent.click(screen.getByRole("button", { name: text.common.next }));
    expect(await screen.findByRole("link", { name: formatId(1) })).toBeInTheDocument();
    expect(screen.getByText(`${text.common.page} 2`)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: text.common.next })).toBeDisabled();
    expect(screen.getByRole("cell", { name: text.common.none })).toBeInTheDocument();
  });

  it("starts from ?page= in the URL", async () => {
    const api = mockApi({ "GET /health": health(), [page(1)]: [scan(1)] });
    renderApp("/scans?page=1");
    expect(await screen.findByRole("link", { name: formatId(1) })).toBeInTheDocument();
    expect(api.mock.calls.map(([url]) => String(url))).toContain(`${appConfig.apiBase}${page(1).slice(4)}`);
  });

  it("a page past the end offers a way back to the first page", async () => {
    mockApi({ "GET /health": health(), [page(0)]: full, [page(3)]: [] });
    renderApp("/scans?page=3");
    expect(await screen.findByText(text.scans.emptyTitle)).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: text.scans.firstPage }));
    expect(await screen.findByRole("link", { name: formatId(500) })).toBeInTheDocument();
  });

  it("an empty history explains how to start", async () => {
    mockApi({ "GET /health": health(), [page(0)]: [] });
    renderApp("/scans");
    expect(await screen.findByText(text.overview.noScansTitle)).toBeInTheDocument();
    expect(screen.getByText(text.overview.noScansDescription)).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: text.scans.firstPage })).not.toBeInTheDocument();
  });
});
