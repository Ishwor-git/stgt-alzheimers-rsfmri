import { keepPreviousData, useQuery } from "@tanstack/react-query";

import { endpoints } from "../endpoints";
import { queryKeys } from "../queryKeys";

/** One page of scans (0-based), keeping the previous page visible while the next loads. */
export function useScans(page: number) {
  return useQuery({
    queryKey: queryKeys.scans(page),
    queryFn: () => endpoints.scans(page),
    placeholderData: keepPreviousData,
  });
}
