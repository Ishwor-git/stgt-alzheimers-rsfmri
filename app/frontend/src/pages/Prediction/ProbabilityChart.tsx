import { useMemo } from "react";

import { Chart } from "@/components/Chart/Chart";
import { text } from "@/config/text";
import { probabilityOption } from "@/features/charts/probabilityOption";
import { useChartLook } from "@/features/charts/useChartLook";

export function ProbabilityChart({
  probabilities,
  predictedClass,
}: {
  probabilities: Record<string, number>;
  predictedClass: string | null;
}) {
  const look = useChartLook();
  const option = useMemo(
    () => probabilityOption(look, probabilities, predictedClass),
    [look, probabilities, predictedClass],
  );
  return <Chart option={option} label={text.charts.probabilities} size="sm" />;
}
