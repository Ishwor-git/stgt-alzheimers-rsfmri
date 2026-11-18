import { useHealth } from "@/api";
import { Badge } from "@/components";
import { text } from "@/config/text";

/** Header pill: model loaded / no model / backend offline (from /api/health). */
export function ModelStatus() {
  const health = useHealth();
  if (health.error) return <Badge tone="offline">{text.modelStatus.offline}</Badge>;
  if (!health.data) return <Badge tone="neutral">{text.modelStatus.checking}</Badge>;
  return health.data.model_loaded ? (
    <Badge tone="modelReady">{text.modelStatus.ready}</Badge>
  ) : (
    <Badge tone="modelMissing">{text.modelStatus.missing}</Badge>
  );
}
