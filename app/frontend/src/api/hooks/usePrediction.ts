import { useQuery } from "@tanstack/react-query";

import { appConfig } from "@/config/app";

import { endpoints } from "../endpoints";
import { isFinished } from "../predictionStatus";
import { queryKeys } from "../queryKeys";

/** Polls every appConfig.pollMs while queued/running; stops once done or failed. */
export function usePrediction(predictionId: number) {
  return useQuery({
    queryKey: queryKeys.prediction(predictionId),
    queryFn: () => endpoints.prediction(predictionId),
    refetchInterval: (query) => (isFinished(query.state.data?.status) ? false : appConfig.pollMs),
  });
}
