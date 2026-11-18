/** Readable names for the generated API types (schema.d.ts, from the backend's OpenAPI). */
import type { components } from "./schema";

type Schemas = components["schemas"];

export type Health = Schemas["HealthOut"];
export type GraphSettings = Schemas["GraphSettingsOut"];
export type AtlasRoi = Schemas["AtlasRoiOut"];
export type Scan = Schemas["ScanOut"];
export type ScanUpload = Schemas["ScanUploadOut"];
export type Prediction = Schemas["PredictionOut"];
export type PredictionStatus = Prediction["status"];
export type Explanation = Schemas["ExplanationOut"];
export type ReportSummary = Schemas["ReportSummaryOut"];
export type TopRoi = Schemas["TopRoiOut"];
export type TopWindow = Schemas["TopWindowOut"];
export type TopConnection = Schemas["TopConnectionOut"];

export interface UploadScanInput {
  file: File;
  /** Pseudonymous ID only; validated again by the backend. */
  subjectLabel?: string;
}
