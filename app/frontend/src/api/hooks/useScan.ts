import { useQuery } from "@tanstack/react-query";

import { endpoints } from "../endpoints";
import { queryKeys } from "../queryKeys";

export function useScan(scanId: number) {
  return useQuery({ queryKey: queryKeys.scan(scanId), queryFn: () => endpoints.scan(scanId) });
}
