import { useQuery } from "@tanstack/react-query";

import { endpoints } from "../endpoints";
import { queryKeys } from "../queryKeys";

/** Full importance maps; only requested once the prediction is done (409 before that). */
export function useExplanation(predictionId: number, enabled: boolean) {
  return useQuery({
    queryKey: queryKeys.explanation(predictionId),
    queryFn: () => endpoints.explanation(predictionId),
    enabled,
    staleTime: Infinity,
  });
}
