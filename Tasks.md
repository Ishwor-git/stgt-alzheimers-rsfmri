# Tasks.md

High-level task groups for the STGT project. See `AGENTS.md` for project context
and constraints.

## 1. Data Acquisition & Preprocessing
- Obtain registered access to ADNI-2 / ADNI-3 rs-fMRI (+ sMRI, labels, metadata).
- Build the preprocessing pipeline: slice-time correction, motion correction,
  MNI152 normalization, spatial smoothing, band-pass temporal filtering.
- Apply Schaefer-200 (cortex) + Tian S1 (subcortex) parcellation and extract
  per-ROI BOLD time series (216 × T matrix per scan, plus the DICOM TR).

## 2. Dynamic Graph Construction
- Implement sliding-window Pearson-correlation functional connectivity.
- Generate per-subject sequences of temporal graph snapshots (nodes = ROIs,
  edges = connectivity weights).
- Implement graph augmentations (node masking, edge perturbation) for
  contrastive training pairs.

## 3. Model Development
- Implement spatial GAT layer (attention over ROI neighborhoods per window).
- Implement Temporal Transformer over the window sequence (with positional
  encoding for graph/temporal structure).
- Implement delayed global pooling and AD/MCI/NC classification head.
- Implement joint training objective: Cross-Entropy + λ·InfoNCE contrastive loss.

## 4. Explainability
- Implement Graph-Based Integrated Gradients (GB-IG) for node/edge attribution.
- Produce spatial (ROI importance), temporal (window importance), and
  connectivity (edge importance) outputs.
- Evaluate explanations for faithfulness, consistency, sparsity, and clinical
  relevance against known AD biomarkers.

## 5. Evaluation & Benchmarking
- Compute Accuracy, Precision, Recall, Specificity, F1, AUC-ROC, confusion matrix.
- Benchmark STGT against ADMGCN baseline on identical splits.
- Compare interpretability quality against ADMGCN's limited explainability.

## 6. Web-Based Clinical Decision Support Platform
- Frontend: scan upload, diagnostic dashboard, 3D brain/attention visualization,
  downloadable PDF report viewer.
- Backend: upload validation, preprocessing orchestration, inference requests,
  atlas retrieval, report generation.
- Database: atlas reference data, scan metadata, predictions, reports,
  visualization artifacts, prediction history.
- Integrate end-to-end workflow: upload → preprocess → infer → explain → report.

## 7. Documentation & Project Management
- Maintain Gantt-chart milestones (proposal, mid-term, Part A/B, final defense).
- Track budget against the Rs. 20,000 cap.
- Prepare proposal, mid-term, and final reports per department requirements.
