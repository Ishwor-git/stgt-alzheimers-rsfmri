import { screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { text } from "@/config/text";

import { health } from "./apiFixtures";
import { mockApi, renderApp, reply } from "./renderApp";

afterEach(() => vi.unstubAllGlobals());

describe("RootLayout", () => {
  it("shows model loaded and the backend's disclaimer", async () => {
    mockApi({ "GET /health": { ...health(true), disclaimer: "Backend says: research only." }, "GET /scans?limit=20&offset=0": [] });
    renderApp("/");
    expect(await screen.findByText(text.modelStatus.ready)).toBeInTheDocument();
    expect(await screen.findByRole("note")).toHaveTextContent("Backend says: research only.");
  });

  it("shows no model", async () => {
    mockApi({ "GET /health": health(false), "GET /scans?limit=20&offset=0": [] });
    renderApp("/");
    expect(await screen.findByText(text.modelStatus.missing)).toBeInTheDocument();
  });

  it("shows backend offline and keeps the local disclaimer", async () => {
    vi.stubGlobal("fetch", vi.fn(async () => Promise.reject(new TypeError("Failed to fetch"))));
    renderApp("/");
    expect(await screen.findByText(text.modelStatus.offline)).toBeInTheDocument();
    expect(screen.getByRole("note")).toHaveTextContent(text.disclaimerFallback);
  });

  it("unknown paths show the not-found page", async () => {
    mockApi({ "GET /health": reply(health()) });
    renderApp("/nope");
    expect(screen.getByRole("heading", { level: 1, name: text.notFound.title })).toBeInTheDocument();
  });
});
