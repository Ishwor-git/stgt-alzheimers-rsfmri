import { useQuery } from "@tanstack/react-query";

import { appConfig } from "@/config/app";

import { endpoints } from "../endpoints";
import { isFinished } from "../predictionStatus";
import { queryKeys } from "../queryKeys";

/** A scan's predictions, newest first; polls while any is still queued/running. */
export function useScanPredictions(scanId: number) {
  return useQuery({
    queryKey: queryKeys.scanPredictions(scanId),
    queryFn: () => endpoints.scanPredictions(scanId),
    refetchInterval: (query) =>
      query.state.data?.some((p) => !isFinished(p.status)) ? appConfig.pollMs : false,
  });
}
