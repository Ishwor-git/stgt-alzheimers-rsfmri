import { QueryClientProvider } from "@tanstack/react-query";
import { act, renderHook, waitFor } from "@testing-library/react";
import type { ReactNode } from "react";
import { afterEach, describe, expect, expectTypeOf, it, vi } from "vitest";

import {
  ApiError,
  createQueryClient,
  type PredictionStatus,
  queryKeys,
  useExplanation,
  usePrediction,
  useUploadScan,
} from "@/api";
import { shouldRetry } from "@/api/queryClient";
import { appConfig } from "@/config/app";
import { text } from "@/config/text";

import { json, mockFetch } from "./fetchMock";

function setup() {
  const client = createQueryClient();
  const wrapper = ({ children }: { children: ReactNode }) => (
    <QueryClientProvider client={client}>{children}</QueryClientProvider>
  );
  return { client, wrapper };
}

afterEach(() => {
  vi.useRealTimers();
  vi.unstubAllGlobals();
});

describe("status labels", () => {
  it("cover exactly the backend's prediction statuses", () => {
    expectTypeOf<keyof typeof text.status>().toEqualTypeOf<PredictionStatus>();
  });
});

describe("shouldRetry", () => {
  it("never retries 4xx, retries network/5xx up to the configured count", () => {
    expect(shouldRetry(0, new ApiError(404, "x"))).toBe(false);
    expect(shouldRetry(0, new ApiError(null, "x"))).toBe(true);
    expect(shouldRetry(0, new ApiError(500, "x"))).toBe(true);
    expect(shouldRetry(appConfig.retries, new ApiError(500, "x"))).toBe(false);
  });
});

describe("usePrediction", () => {
  it.each(["done", "failed"] as const)("polls while queued/running and stops at %s", async (final) => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    const fetch = mockFetch(json({ id: 1, status: "queued" }), json({ id: 1, status: "running" }), json({ id: 1, status: final }));
    const { result } = renderHook(() => usePrediction(1), { wrapper: setup().wrapper });

    await waitFor(() => expect(result.current.data?.status).toBe("queued"));
    await act(() => vi.advanceTimersByTimeAsync(appConfig.pollMs));
    await waitFor(() => expect(result.current.data?.status).toBe("running"));
    await act(() => vi.advanceTimersByTimeAsync(appConfig.pollMs));
    await waitFor(() => expect(result.current.data?.status).toBe(final));

    await act(() => vi.advanceTimersByTimeAsync(appConfig.pollMs * 5));
    expect(fetch).toHaveBeenCalledTimes(3);
  });
});

describe("useExplanation", () => {
  it("makes no request until enabled", async () => {
    const fetch = mockFetch(json({ prediction_id: 1 }));
    const { wrapper } = setup();
    const { result, rerender } = renderHook(({ enabled }) => useExplanation(1, enabled), {
      wrapper,
      initialProps: { enabled: false },
    });
    expect(fetch).not.toHaveBeenCalled();
    rerender({ enabled: true });
    await waitFor(() => expect(result.current.data).toEqual({ prediction_id: 1 }));
    expect(fetch).toHaveBeenCalledOnce();
  });
});

describe("useUploadScan", () => {
  it("invalidates the scan lists on success", async () => {
    mockFetch(json({ id: 1, duplicate_scan_ids: [] }, 201));
    const { client, wrapper } = setup();
    const invalidate = vi.spyOn(client, "invalidateQueries");
    const { result } = renderHook(() => useUploadScan(), { wrapper });
    await act(() => result.current.mutateAsync({ file: new File(["x"], "scan.npz") }));
    expect(invalidate).toHaveBeenCalledWith({ queryKey: queryKeys.scanLists });
  });

  it("exposes the user message on failure", async () => {
    mockFetch(json({ detail: "File exceeds 50 MB" }, 413));
    const { result } = renderHook(() => useUploadScan(), { wrapper: setup().wrapper });
    act(() => result.current.mutate({ file: new File(["x"], "big.npz") }));
    await waitFor(() => expect(result.current.error?.message).toBe("File exceeds 50 MB"));
  });
});
