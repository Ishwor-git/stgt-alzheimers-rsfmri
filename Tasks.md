# Tasks.md

High-level task groups for the STGT project. See `AGENTS.md` for project context
and constraints.

Status as of 2026-11-18: [x] implemented and tested, [~] partly done, [ ] not started.
No model has been trained on real ADNI data yet.

## 1. Data Acquisition & Preprocessing
- [ ] Obtain registered access to ADNI-2 / ADNI-3 rs-fMRI (+ sMRI, labels, metadata).
- [~] Build the preprocessing pipeline: slice-time correction, motion correction,
  MNI152 normalization, spatial smoothing, band-pass temporal filtering.
  (Nextflow + SPM12 pipeline built and smoke-tested on 3 subjects; ADNI-3 multiband
  slice timing still open.)
- [~] Apply Schaefer-200 (cortex) + Tian S1 (subcortex) parcellation and extract
  per-ROI BOLD time series (216 × T matrix per scan, plus the DICOM TR).
  (Implemented; the smoke-test outputs predate it and must be regenerated.)
- [ ] Build `data/manifest.csv` (scan_id, RID, label, TR) from ADNIMERGE.

## 2. Dynamic Graph Construction
- [x] Implement sliding-window Pearson-correlation functional connectivity
  (windows in seconds, scans resampled to a 3 s TR).
- [x] Generate per-subject sequences of temporal graph snapshots (nodes = ROIs,
  edges = connectivity weights).
- [x] Implement graph augmentations (node masking, edge perturbation) for
  contrastive training pairs.

## 3. Model Development
- [x] Implement spatial GAT layer (attention over ROI neighborhoods per window).
- [x] Implement Temporal Transformer over the window sequence (with positional
  encoding; batched with padding masks).
- [x] Implement delayed global pooling and AD/MCI/NC classification head.
- [x] Implement joint training objective: Cross-Entropy + λ·InfoNCE contrastive loss
  (participant-level stratified split saved to JSON).
- [ ] Train on ADNI data and select the checkpoint by validation macro-F1.

## 4. Explainability
- [x] Implement Graph-Based Integrated Gradients (GB-IG) for node/edge attribution.
- [x] Produce spatial (ROI importance), temporal (window importance), and
  connectivity (edge importance) outputs (top-k report + full maps).
- [ ] Evaluate explanations for faithfulness, consistency, sparsity, and clinical
  relevance against known AD biomarkers.

## 5. Evaluation & Benchmarking
- [x] Compute Accuracy, Precision, Recall, Specificity, F1, AUC-ROC, confusion matrix.
- [ ] Benchmark STGT against ADMGCN baseline on identical splits (split file ready).
- [ ] Compare interpretability quality against ADMGCN's limited explainability.

## 6. Web-Based Research Dashboard
- [x] Frontend: scan upload, scan history, prediction dashboard (probabilities,
  report tables, importance charts, ROI × window heatmap), 3D brain view (Niivue,
  MNI152 template), PDF report download; config-driven theming, light/dark
  (React + Vite, `app/frontend/`). Not yet checked against a real trained model.
- [~] Backend: upload validation, inference requests, atlas retrieval, report
  generation (FastAPI, done for preprocessed .npz uploads). Raw DICOM upload with
  preprocessing orchestration (phase 2) not started.
- [x] Database: atlas reference data, scan metadata, predictions, reports,
  importance maps, prediction history (SQLite via SQLAlchemy).
- [ ] Integrate end-to-end workflow: upload → preprocess → infer → explain → report.

## 7. Documentation & Project Management
- Maintain Gantt-chart milestones (proposal, mid-term, Part A/B, final defense).
- Track budget against the Rs. 20,000 cap.
- Prepare proposal, mid-term, and final reports per department requirements.
- [~] Code docs: preprocessing, backend and frontend docs current; model, graph,
  training, explainability and evaluation docs pending.
