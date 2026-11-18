import { screen, within } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { reportUrl } from "@/api";
import { text } from "@/config/text";
import { formatId } from "@/utils/format";

import { charts } from "../mocks/echartsCore";
import { Niivue } from "../mocks/niivue";
import { atlas, explanation, health, prediction } from "./apiFixtures";
import { mockApi, renderApp } from "./renderApp";

vi.mock("echarts/core", () => import("../mocks/echartsCore"));
vi.mock("echarts/charts", () => import("../mocks/echartsParts"));
vi.mock("echarts/components", () => import("../mocks/echartsParts"));
vi.mock("echarts/renderers", () => import("../mocks/echartsParts"));
vi.mock("@niivue/niivue", () => import("../mocks/niivue"));

afterEach(() => {
  vi.unstubAllGlobals();
  charts.length = 0;
  Niivue.reset();
});

const done = (scanId = 1) => ({
  "GET /health": health(),
  "GET /predictions/5": prediction(5, "done", scanId),
  "GET /predictions/5/explanation": explanation(5),
  "GET /atlas": atlas,
});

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
    mockApi(done(2));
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
    expect(screen.getByRole("link", { name: `${text.scanFields.id} ${formatId(2)}` })).toHaveAttribute("href", "/scans/2");
  });

  it("never uses diagnosis wording outside the disclaimer", async () => {
    mockApi(done());
    const { container } = renderApp("/predictions/5");
    await screen.findByRole("region", { name: t.predictedClass });
    const clone = container.cloneNode(true) as HTMLElement;
    clone.querySelectorAll('[role="note"]').forEach((n) => n.remove());
    expect(clone.textContent).not.toMatch(/diagnos/i);
  });

  it("shows charts and the 3D brain from the explanation and atlas", async () => {
    mockApi(done());
    renderApp("/predictions/5");
    expect(await screen.findByRole("img", { name: text.charts.windows })).toBeInTheDocument();
    expect(screen.getByRole("img", { name: text.charts.probabilities })).toBeInTheDocument();
    expect(await screen.findByRole("img", { name: text.charts.heatmap })).toBeInTheDocument();
    expect(await screen.findByRole("img", { name: text.brain.label })).toBeInTheDocument();
    await vi.waitFor(() => expect(Niivue.instances.at(-1)?.loadConnectome).toHaveBeenCalled());
    expect(charts.length).toBeGreaterThanOrEqual(3);
  });

  it("handles unknown predictions", async () => {
    mockApi({ "GET /health": health(), "GET /predictions/99": () => new Response(JSON.stringify({ detail: "x" }), { status: 404 }) });
    renderApp("/predictions/99");
    expect(await screen.findByText(text.prediction.notFound)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: text.scanDetail.backToScans })).toHaveAttribute("href", "/scans");
  });

  it("announces the status in a live region and sets the tab title", async () => {
    mockApi({ "GET /health": health(), "GET /predictions/7": prediction(7, "running") });
    renderApp("/predictions/7");
    const announced = await screen.findByText(`${text.prediction.status}: ${text.status.running}`);
    expect(announced.closest("[role=status]")).not.toBeNull();
    expect(document.title).toBe(`${text.prediction.title} ${formatId(7)}${text.layout.titleSeparator}${text.appName}`);
  });
});
