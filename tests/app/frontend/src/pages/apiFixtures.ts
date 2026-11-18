/** Canned backend responses for page tests (shapes from the generated API types). */
import type { Health, Prediction, ReportSummary, Scan, ScanUpload } from "@/api";
import { text } from "@/config/text";

export const DISCLAIMER = text.disclaimerFallback;

export function health(modelLoaded = true): Health {
  return {
    status: "ok",
    database_ok: true,
    model_loaded: modelLoaded,
    model_version: modelLoaded ? "abc123def456" : null,
    graph_settings: { n_rois: 216, window_seconds: 90, stride_seconds: 15, target_tr: 3, top_k_edges: 10 },
    disclaimer: DISCLAIMER,
  };
}

export function scan(id = 1, label: string | null = "sub-001"): Scan {
  return {
    id,
    subject_label: label,
    n_rois: 216,
    n_volumes: 140,
    tr: 3,
    duration_s: 420,
    uploaded_at: "2026-11-18T10:00:00Z",
  };
}

export function uploaded(id: number, duplicates: number[] = []): ScanUpload {
  return { ...scan(id), duplicate_scan_ids: duplicates };
}

export const report: ReportSummary = {
  roi_importance: {
    top_rois: [
      { roi_index: 7, label: "LH_Default_pCunPCC_1", hemisphere: "LH", network: "Default Mode", importance: 1, direction: "supports" },
      { roi_index: 210, label: "HIP-rh", hemisphere: "RH", network: "Subcortex", importance: 0.82, direction: "opposes" },
    ],
  },
  temporal_importance: { important_time_windows: [{ window: 1, score: 1, start_s: 15, end_s: 105 }] },
  connectivity_importance: { top_connections: [{ roi1: "LH_Default_pCunPCC_1", roi2: "HIP-rh", importance: 0.9 }] },
  explanation_summary: {
    subject_id: null,
    predicted_class: "MCI",
    class_probabilities: { NC: 0.2, MCI: 0.5, AD: 0.3 },
    disclaimer: DISCLAIMER,
    explained_class: "MCI",
    explained_class_probability: 0.5,
    completeness_error: 0.000123,
    atlas_labels: "atlas",
    top_roi: "LH_Default_pCunPCC_1",
  },
  disclaimer: DISCLAIMER,
};

export function prediction(id: number, status: Prediction["status"], scanId = 1): Prediction {
  const done = status === "done";
  return {
    id,
    scan_id: scanId,
    status,
    error: status === "failed" ? "Scan is too short for one window" : null,
    model_version: "abc123def456",
    class_probabilities: done ? { NC: 0.2, MCI: 0.5, AD: 0.3 } : null,
    predicted_class: done ? "MCI" : null,
    explained_class: done ? "MCI" : null,
    completeness_error: done ? 0.000123 : null,
    report_summary: done ? report : null,
    created_at: "2026-11-18T10:00:00Z",
    started_at: null,
    finished_at: done ? "2026-11-18T10:01:00Z" : null,
    disclaimer: DISCLAIMER,
  };
}
