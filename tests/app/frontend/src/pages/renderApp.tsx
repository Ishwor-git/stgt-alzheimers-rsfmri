/** Renders the real routes at a path against a mocked backend. */
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { vi } from "vitest";

import { appConfig } from "@/config/app";
import { AppRoutes } from "@/pages/AppRoutes";
import { ThemeProvider } from "@/theme/ThemeProvider";

type Handler = (init: RequestInit | undefined) => Response;

export function reply(body: unknown, status = 200): Handler {
  return () => new Response(JSON.stringify(body), { status, headers: { "content-type": "application/json" } });
}

/** Keys are "METHOD /path?query" relative to apiBase; unknown requests fail the test loudly. */
export function mockApi(handlers: Record<string, Handler | unknown>) {
  const fn = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
    const key = `${init?.method ?? "GET"} ${String(input).slice(appConfig.apiBase.length)}`;
    if (!(key in handlers)) throw new Error(`Unmocked request: ${key}`);
    const handler = handlers[key];
    return typeof handler === "function" ? (handler as Handler)(init) : reply(handler)(init);
  });
  vi.stubGlobal("fetch", fn);
  return fn;
}

export function renderApp(path: string) {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false }, mutations: { retry: false } } });
  return render(
    <QueryClientProvider client={client}>
      <ThemeProvider>
        <MemoryRouter initialEntries={[path]}>
          <AppRoutes />
        </MemoryRouter>
      </ThemeProvider>
    </QueryClientProvider>,
  );
}
