import { fireEvent, screen, within } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { text } from "@/config/text";
import { formatId } from "@/utils/format";

import { health, prediction, scan } from "./apiFixtures";
import { mockApi, renderApp, reply } from "./renderApp";

afterEach(() => vi.unstubAllGlobals());

const runButton = () => screen.getByRole("button", { name: text.scanDetail.run });

describe("ScanDetailPage", () => {
  it("shows the scan and its prediction history", async () => {
    mockApi({ "GET /health": health(), "GET /scans/1": scan(1), "GET /scans/1/predictions": [prediction(3, "done")] });
    renderApp("/scans/1");
    expect(await screen.findByText("sub-001")).toBeInTheDocument();
    expect(screen.getByText("7 min 0 s")).toBeInTheDocument();
    const table = await screen.findByRole("table", { name: text.scanDetail.tableLabel });
    expect(within(table).getByRole("link", { name: formatId(3) })).toHaveAttribute("href", "/predictions/3");
    expect(within(table).getByText(text.status.done)).toBeInTheDocument();
  });

  it("runs a prediction and opens it", async () => {
    mockApi({
      "GET /health": health(true),
      "GET /scans/1": scan(1),
      "GET /scans/1/predictions": [],
      "POST /scans/1/predictions": reply(prediction(5, "queued"), 202),
      "GET /predictions/5": prediction(5, "queued"),
    });
    renderApp("/scans/1");
    expect(await screen.findByText(text.scanDetail.noPredictions)).toBeInTheDocument();
    await vi.waitFor(() => expect(runButton()).toBeEnabled());
    fireEvent.click(runButton());
    // The prediction route is lazily loaded, so its first render can take longer.
    expect(
      await screen.findByRole("heading", { level: 1, name: `${text.prediction.title} ${formatId(5)}` }, { timeout: 5000 }),
    ).toBeInTheDocument();
    expect(screen.getByText(text.prediction.pending)).toBeInTheDocument();
  });

  it("disables running without a model and says why", async () => {
    mockApi({ "GET /health": health(false), "GET /scans/1": scan(1), "GET /scans/1/predictions": [] });
    renderApp("/scans/1");
    expect(await screen.findByText(text.errors.noModel)).toBeInTheDocument();
    expect(runButton()).toBeDisabled();
  });

  it("handles unknown and malformed scan ids", async () => {
    mockApi({
      "GET /health": health(),
      "GET /scans/77": reply({ detail: "Scan 77 not found" }, 404),
      "GET /scans/77/predictions": reply({ detail: "Scan 77 not found" }, 404),
    });
    const { unmount } = renderApp("/scans/77");
    expect(await screen.findByText(text.scanDetail.notFound)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: text.scanDetail.backToScans })).toHaveAttribute("href", "/scans");
    unmount();
    renderApp("/scans/abc");
    expect(screen.getByRole("heading", { level: 1, name: text.notFound.title })).toBeInTheDocument();
  });
});
