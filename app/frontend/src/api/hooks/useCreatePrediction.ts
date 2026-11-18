import { useMutation, useQueryClient } from "@tanstack/react-query";

import { endpoints } from "../endpoints";
import { queryKeys } from "../queryKeys";

/** Queues a prediction (or returns the one already queued/running for this scan). */
export function useCreatePrediction(scanId: number) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: () => endpoints.createPrediction(scanId),
    onSuccess: (prediction) => {
      client.setQueryData(queryKeys.prediction(prediction.id), prediction);
      return client.invalidateQueries({ queryKey: queryKeys.scanPredictions(scanId) });
    },
  });
}
