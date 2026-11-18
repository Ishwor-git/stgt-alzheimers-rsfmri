/** Canned backend responses for page tests (shapes from the generated API types). */
import type { AtlasRoi, Explanation, Health, Prediction, ReportSummary, Scan, ScanUpload } from "@/api";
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

/** Small atlas: two Default-mode ROIs, one visual, one subcortical (indices 0..3). */
export const atlas: AtlasRoi[] = [
  { index: 0, label: "LH_Vis_1", hemisphere: "LH", network: "Vis", region: null, mni_x: -20, mni_y: -90, mni_z: 0, network_full_name: "Visual" },
  { index: 1, label: "LH_Default_pCunPCC_1", hemisphere: "LH", network: "Default", region: "pCunPCC", mni_x: -5, mni_y: -55, mni_z: 30, network_full_name: "Default Mode" },
  { index: 2, label: "HIP-rh", hemisphere: "RH", network: "Subcortex", region: null, mni_x: 28, mni_y: -22, mni_z: -14, network_full_name: "Subcortex" },
  { index: 3, label: "RH_Default_PFC_1", hemisphere: "RH", network: "Default", region: "PFC", mni_x: 8, mni_y: 50, mni_z: 10, network_full_name: "Default Mode" },
];

export function explanation(predictionId = 5): Explanation {
  return {
    prediction_id: predictionId,
    explained_class: "MCI",
    n_windows: 3,
    window_seconds: 90,
    stride_seconds: 15,
    window_start_s: [0, 15, 30],
    roi_importance: [0.1, 1, 0.8, 0],
    roi_direction: [0.2, 0.5, -0.4, 0],
    window_importance: [0.3, 1, 0.6],
    roi_window_importance: [
      [0.1, 0.2, 0.1],
      [0.5, 1, 0.7],
      [0.4, 0.9, 0.3],
      [0, 0, 0],
    ],
    disclaimer: DISCLAIMER,
  };
}
