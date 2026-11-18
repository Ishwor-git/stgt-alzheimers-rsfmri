import { afterEach, describe, expect, it, vi } from "vitest";

import { ApiError, endpoints, reportUrl } from "@/api";
import { appConfig } from "@/config/app";
import { text } from "@/config/text";

import { calledUrl, json, mockFetch } from "./fetchMock";

afterEach(() => vi.unstubAllGlobals());

async function failure(promise: Promise<unknown>): Promise<ApiError> {
  const error = await promise.catch((e: unknown) => e);
  expect(error).toBeInstanceOf(ApiError);
  return error as ApiError;
}

describe("api client", () => {
  it("returns JSON from the configured base URL", async () => {
    const fetch = mockFetch(json({ id: 3 }));
    await expect(endpoints.scan(3)).resolves.toEqual({ id: 3 });
    expect(calledUrl(fetch)).toBe(`${appConfig.apiBase}/scans/3`);
  });

  it("pages scans with limit/offset from config", async () => {
    const fetch = mockFetch(json([]));
    await endpoints.scans(2);
    expect(calledUrl(fetch)).toBe(
      `${appConfig.apiBase}/scans?limit=${appConfig.pageSize}&offset=${2 * appConfig.pageSize}`,
    );
  });

  it.each([
    [404, "Scan 9 not found", text.errors.notFound],
    [503, "No trained model is loaded", text.errors.noModel],
    [500, "Internal Server Error", text.errors.unknown],
    [409, "Prediction 1 is running; explanation is available once it is done", "Prediction 1 is running; explanation is available once it is done"],
    [413, "File exceeds 50 MB", "File exceeds 50 MB"],
    [422, "subject_label must be a pseudonymous ID", "subject_label must be a pseudonymous ID"],
  ])("status %i -> user message", async (status, detail, message) => {
    mockFetch(json({ detail }, status));
    const error = await failure(endpoints.scan(9));
    expect(error.status).toBe(status);
    expect(error.message).toBe(message);
    expect(error.detail).toBe(detail);
  });

  it("422 with FastAPI's field-error list falls back to the generic message", async () => {
    mockFetch(json({ detail: [{ loc: ["body", "file"], msg: "Field required" }] }, 422));
    expect((await failure(endpoints.scan(1))).message).toBe(text.errors.invalid);
  });

  it("network failures have no status and the network message", async () => {
    mockFetch(new TypeError("Failed to fetch"));
    const error = await failure(endpoints.health());
    expect(error.status).toBeNull();
    expect(error.message).toBe(text.errors.network);
    expect(error.isClientError).toBe(false);
  });

  it("uploads as multipart with the optional pseudonymous label", async () => {
    const fetch = mockFetch(json({ id: 1, duplicate_scan_ids: [] }, 201));
    const file = new File(["x"], "scan.npz");
    await endpoints.uploadScan({ file, subjectLabel: "sub-001" });
    await endpoints.uploadScan({ file });
    const [, first] = fetch.mock.calls[0] as unknown as [string, RequestInit];
    const [, second] = fetch.mock.calls[1] as unknown as [string, RequestInit];
    expect(first.method).toBe("POST");
    const form = first.body as FormData;
    expect(form.get("file")).toBeInstanceOf(File);
    expect(form.get("subject_label")).toBe("sub-001");
    expect((second.body as FormData).has("subject_label")).toBe(false);
  });

  it("queues a prediction with a bodyless POST and links the PDF report", async () => {
    const fetch = mockFetch(json({ id: 5, status: "queued" }, 202));
    await endpoints.createPrediction(4);
    const [url, init] = fetch.mock.calls[0] as unknown as [string, RequestInit];
    expect(url).toBe(`${appConfig.apiBase}/scans/4/predictions`);
    expect(init.method).toBe("POST");
    expect(init.body).toBeUndefined();
    expect(reportUrl(5)).toBe(`${appConfig.apiBase}/predictions/5/report.pdf`);
  });
});
