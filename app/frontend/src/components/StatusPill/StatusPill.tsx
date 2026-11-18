import type { PredictionStatus } from "@/api/types";
import { text } from "@/config/text";

import { Badge } from "../Badge/Badge";

/** Status label in the badge tone of the same name (components.badge.tones). */
export function StatusPill({ status }: { status: PredictionStatus }) {
  return <Badge tone={status}>{text.status[status]}</Badge>;
}
