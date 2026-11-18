import { QueryClient } from "@tanstack/react-query";

import { appConfig } from "@/config/app";

import { ApiError } from "./ApiError";

/** Retries network errors and 5xx a few times; 4xx answers are final. */
export function shouldRetry(failureCount: number, error: unknown): boolean {
  if (error instanceof ApiError && error.isClientError) return false;
  return failureCount < appConfig.retries;
}

export function createQueryClient(): QueryClient {
  return new QueryClient({
    defaultOptions: {
      queries: { retry: shouldRetry, refetchOnWindowFocus: false },
      mutations: { retry: false },
    },
  });
}
