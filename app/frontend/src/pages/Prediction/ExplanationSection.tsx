import { lazy, Suspense, useMemo } from "react";

import { type AtlasRoi, type Explanation, type ReportSummary, useAtlas, useExplanation } from "@/api";
import { Card, ErrorBoundary, QueryStatus, Spinner } from "@/components";
import { Chart } from "@/components/Chart/Chart";
import { text } from "@/config/text";
import { roiWindowHeatmapOption } from "@/features/charts/roiWindowHeatmapOption";
import { useChartLook } from "@/features/charts/useChartLook";
import { windowImportanceOption } from "@/features/charts/windowImportanceOption";

const BrainView = lazy(() => import("@/features/brain/BrainView"));

const t = text.explanation;

function WindowsCard({ explanation }: { explanation: Explanation }) {
  const look = useChartLook();
  const option = useMemo(() => windowImportanceOption(look, explanation), [look, explanation]);
  return (
    <Card title={t.windowsTitle}>
      <Chart option={option} label={text.charts.windows} />
    </Card>
  );
}

function HeatmapCard({ explanation, atlas }: { explanation: Explanation; atlas: readonly AtlasRoi[] }) {
  const look = useChartLook();
  const option = useMemo(() => roiWindowHeatmapOption(look, explanation, atlas), [look, explanation, atlas]);
  return (
    <Card title={t.heatmapTitle}>
      <Chart option={option} label={text.charts.heatmap} size="lg" />
    </Card>
  );
}

/** Full GB-IG maps (fetched only for finished predictions): brain, timeline, heatmap. */
export function ExplanationSection({ predictionId, report }: { predictionId: number; report: ReportSummary }) {
  const explanation = useExplanation(predictionId, true);
  const atlas = useAtlas();
  return (
    <QueryStatus query={explanation} errorTitle={t.title}>
      {(exp) => (
        <>
          <QueryStatus query={atlas} errorTitle={t.atlasTitle}>
            {(rois) => (
              <Card title={text.brain.title}>
                {/* A failing 3D view (or its chunk failing to load) only affects this card. */}
                <ErrorBoundary title={text.brain.title}>
                  <Suspense fallback={<Spinner />}>
                    <BrainView
                      atlas={rois}
                      roiImportance={exp.roi_importance}
                      connections={report.connectivity_importance.top_connections}
                    />
                  </Suspense>
                </ErrorBoundary>
              </Card>
            )}
          </QueryStatus>
          <WindowsCard explanation={exp} />
          {atlas.data && <HeatmapCard explanation={exp} atlas={atlas.data} />}
        </>
      )}
    </QueryStatus>
  );
}
