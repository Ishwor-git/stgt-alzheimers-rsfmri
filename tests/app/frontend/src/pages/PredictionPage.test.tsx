import { screen, within } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { reportUrl } from "@/api";
import { text } from "@/config/text";

import { health, prediction } from "./apiFixtures";
import { mockApi, renderApp } from "./renderApp";

afterEach(() => vi.unstubAllGlobals());

const t = text.prediction;

describe("PredictionPage", () => {
  it("shows progress while queued or running", async () => {
    mockApi({ "GET /health": health(), "GET /predictions/5": prediction(5, "running") });
    renderApp("/predictions/5");
    expect(await screen.findByText(t.pending)).toBeInTheDocument();
    expect(screen.getByText(text.status.running)).toBeInTheDocument();
    expect(screen.queryByRole("link", { name: t.downloadPdf })).not.toBeInTheDocument();
  });

  it("shows the backend's reason when the prediction failed", async () => {
    mockApi({ "GET /health": health(), "GET /predictions/5": prediction(5, "failed") });
    renderApp("/predictions/5");
    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent(t.failedTitle);
    expect(alert).toHaveTextContent("Scan is too short for one window");
  });

  it("shows results, report tables and the PDF link when done", async () => {
    mockApi({ "GET /health": health(), "GET /predictions/5": prediction(5, "done", 2) });
    renderApp("/predictions/5");

    const classCard = await screen.findByRole("region", { name: t.predictedClass });
    const probabilities = within(classCard).getByRole("table", { name: t.probabilitiesLabel });
    const mciRow = within(probabilities).getByText(t.predictedMark).closest("tr")!;
    expect(mciRow).toHaveTextContent("MCI");
    expect(mciRow).toHaveTextContent("50.0%");

    const rois = screen.getByRole("table", { name: t.topRois });
    expect(within(rois).getByText("HIP-rh").closest("tr")).toHaveTextContent(t.opposes);
    expect(screen.getByRole("table", { name: t.keyWindows })).toHaveTextContent("15 s – 1 min 45 s");
    expect(screen.getByRole("table", { name: t.topConnections })).toHaveTextContent("0.90");
    expect(screen.getByText("0.000123")).toBeInTheDocument();

    const pdf = screen.getByRole("link", { name: t.downloadPdf });
    expect(pdf).toHaveAttribute("href", reportUrl(5));
    expect(pdf).toHaveAttribute("download");
    expect(screen.getByRole("link", { name: `${text.scanFields.id} #2` })).toHaveAttribute("href", "/scans/2");
  });

  it("never uses diagnosis wording outside the disclaimer", async () => {
    mockApi({ "GET /health": health(), "GET /predictions/5": prediction(5, "done") });
    const { container } = renderApp("/predictions/5");
    await screen.findByRole("region", { name: t.predictedClass });
    const clone = container.cloneNode(true) as HTMLElement;
    clone.querySelectorAll('[role="note"]').forEach((n) => n.remove());
    expect(clone.textContent).not.toMatch(/diagnos/i);
  });

  it("handles unknown predictions", async () => {
    mockApi({ "GET /health": health(), "GET /predictions/99": () => new Response(JSON.stringify({ detail: "x" }), { status: 404 }) });
    renderApp("/predictions/99");
    expect(await screen.findByText(text.errors.notFound)).toBeInTheDocument();
  });
});
