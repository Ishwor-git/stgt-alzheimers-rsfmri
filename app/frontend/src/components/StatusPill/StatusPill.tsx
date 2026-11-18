import { text } from "@/config/text";

import { Badge } from "../Badge/Badge";

/** Prediction job status, as returned by the backend. */
export type PredictionStatus = keyof typeof text.status;

/** Status label in the badge tone of the same name (components.badge.tones). */
export function StatusPill({ status }: { status: PredictionStatus }) {
  return <Badge tone={status}>{text.status[status]}</Badge>;
}
