import { useQuery } from "@tanstack/react-query";

import { endpoints } from "../endpoints";
import { queryKeys } from "../queryKeys";

export function useScanPredictions(scanId: number) {
  return useQuery({
    queryKey: queryKeys.scanPredictions(scanId),
    queryFn: () => endpoints.scanPredictions(scanId),
  });
}
