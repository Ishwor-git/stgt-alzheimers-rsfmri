import type { PredictionStatus } from "./types";

/** done/failed never change again, so polling stops there. */
export function isFinished(status: PredictionStatus | undefined): boolean {
  return status === "done" || status === "failed";
}
