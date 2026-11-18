import { useMutation, useQueryClient } from "@tanstack/react-query";

import { endpoints } from "../endpoints";
import { queryKeys } from "../queryKeys";

export function useUploadScan() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: endpoints.uploadScan,
    onSuccess: () => client.invalidateQueries({ queryKey: queryKeys.scanLists }),
  });
}
