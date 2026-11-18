/** Test helper: replaces global fetch with a queue of canned responses. */
import { vi } from "vitest";

export function json(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), { status, headers: { "content-type": "application/json" } });
}

/** Each call returns the next response (the last one repeats); returns the mock. */
export function mockFetch(...responses: Array<Response | Error>) {
  let i = 0;
  const fn = vi.fn(async () => {
    const next = responses[Math.min(i++, responses.length - 1)]!;
    if (next instanceof Error) throw next;
    return next.clone();
  });
  vi.stubGlobal("fetch", fn);
  return fn;
}

export function calledUrl(fn: ReturnType<typeof mockFetch>, call = 0): string {
  return String((fn.mock.calls[call] as unknown[] | undefined)?.[0]);
}
