import { useQuery } from "@tanstack/react-query";

import { endpoints } from "../endpoints";
import { queryKeys } from "../queryKeys";

/** The atlas is fixed reference data: fetched once per session. */
export function useAtlas() {
  return useQuery({ queryKey: queryKeys.atlas, queryFn: endpoints.atlas, staleTime: Infinity, gcTime: Infinity });
}
