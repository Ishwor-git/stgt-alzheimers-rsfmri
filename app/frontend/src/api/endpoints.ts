/** One function per backend endpoint (paths relative to appConfig.apiBase). */
import { appConfig } from "@/config/app";

import { getJson, post, postForm } from "./client";
import type { AtlasRoi, Explanation, Health, Prediction, Scan, ScanUpload, UploadScanInput } from "./types";

export const endpoints = {
  health: () => getJson<Health>("/health"),
  atlas: () => getJson<AtlasRoi[]>("/atlas"),
  /** Newest first; page is 0-based, appConfig.pageSize per page. */
  scans: (page: number) =>
    getJson<Scan[]>(`/scans?limit=${appConfig.pageSize}&offset=${page * appConfig.pageSize}`),
  scan: (scanId: number) => getJson<Scan>(`/scans/${scanId}`),
  uploadScan: ({ file, subjectLabel }: UploadScanInput) => {
    const form = new FormData();
    form.append("file", file);
    if (subjectLabel) form.append("subject_label", subjectLabel);
    return postForm<ScanUpload>("/scans", form);
  },
  scanPredictions: (scanId: number) => getJson<Prediction[]>(`/scans/${scanId}/predictions`),
  createPrediction: (scanId: number) => post<Prediction>(`/scans/${scanId}/predictions`),
  prediction: (predictionId: number) => getJson<Prediction>(`/predictions/${predictionId}`),
  explanation: (predictionId: number) => getJson<Explanation>(`/predictions/${predictionId}/explanation`),
};

/** PDF report link (a plain download, not fetched by the client). */
export function reportUrl(predictionId: number): string {
  return `${appConfig.apiBase}/predictions/${predictionId}/report.pdf`;
}
