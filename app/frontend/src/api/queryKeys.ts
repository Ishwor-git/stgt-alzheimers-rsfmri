/** React Query cache keys, one place so invalidation stays consistent. */
export const queryKeys = {
  health: ["health"] as const,
  atlas: ["atlas"] as const,
  scanLists: ["scans", "list"] as const,
  scans: (page: number) => ["scans", "list", page] as const,
  scan: (scanId: number) => ["scans", "detail", scanId] as const,
  scanPredictions: (scanId: number) => ["scans", "detail", scanId, "predictions"] as const,
  prediction: (predictionId: number) => ["predictions", predictionId] as const,
  explanation: (predictionId: number) => ["predictions", predictionId, "explanation"] as const,
};
