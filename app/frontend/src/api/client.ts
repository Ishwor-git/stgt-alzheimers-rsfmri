/** fetch wrapper: base URL from config, JSON in/out, failures as ApiError with a user message. */
import { appConfig } from "@/config/app";
import { text } from "@/config/text";

import { ApiError } from "./ApiError";
import { errorMessage } from "./errorMessage";

async function readDetail(response: Response): Promise<unknown> {
  try {
    const body: unknown = await response.json();
    return body && typeof body === "object" && "detail" in body ? body.detail : undefined;
  } catch {
    return undefined;
  }
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`${appConfig.apiBase}${path}`, {
      ...init,
      headers: { Accept: "application/json", ...init.headers },
    });
  } catch (cause) {
    throw new ApiError(null, text.errors.network, undefined, { cause });
  }
  if (!response.ok) {
    const detail = await readDetail(response);
    throw new ApiError(response.status, errorMessage(response.status, detail), detail);
  }
  return (await response.json()) as T;
}

export function getJson<T>(path: string): Promise<T> {
  return request<T>(path);
}

/** POST without a body (e.g. queue a prediction). */
export function post<T>(path: string): Promise<T> {
  return request<T>(path, { method: "POST" });
}

/** multipart/form-data POST; the browser sets the boundary header. */
export function postForm<T>(path: string, form: FormData): Promise<T> {
  return request<T>(path, { method: "POST", body: form });
}
