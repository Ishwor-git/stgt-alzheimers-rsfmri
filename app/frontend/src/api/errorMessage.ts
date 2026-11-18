/**
 * HTTP status -> message shown to the user. For statuses where the backend
 * writes a specific, user-safe reason (e.g. "File exceeds 50 MB"), that
 * `detail` string is shown instead of the generic text.
 */
import { text } from "@/config/text";

const BY_STATUS: Record<number, string> = {
  404: text.errors.notFound,
  409: text.errors.notReady,
  413: text.errors.tooLarge,
  422: text.errors.invalid,
  503: text.errors.noModel,
};

/** Statuses whose string `detail` is more useful than the generic message. */
const DETAIL_STATUSES = new Set([409, 413, 422]);

export function errorMessage(status: number, detail: unknown): string {
  if (DETAIL_STATUSES.has(status) && typeof detail === "string" && detail) return detail;
  return BY_STATUS[status] ?? text.errors.unknown;
}
