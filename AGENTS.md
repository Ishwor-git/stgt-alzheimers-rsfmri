# AGENTS.md

## Project
**Spatiotemporal Graph Transformer (STGT) for Clinically Interpretable Early
Alzheimer's Disease Detection using rs-fMRI**

A major project (Tribhuvan University, IOE Thapathali) that models the brain as a
dynamic graph over time rather than a single static connectivity matrix. A spatial
Graph Attention Network (GAT) learns inter-region relationships within each sliding
time window; a Temporal Transformer models how regions evolve across windows.
Self-supervised Graph Contrastive Learning (GCL/InfoNCE) improves generalization
under limited labeled data, and Graph-Based Integrated Gradients (GB-IG) provide
region- and time-level explanations for clinicians.

## Very High Level project Objective
Develop an explainable spatiotemporal graph-based model that classifies subjects as
AD / MCI / NC from rs-fMRI, capturing dynamic (chronnectome) connectivity patterns
that static-connectivity baselines (e.g., ADMGCN) miss — while remaining accurate,
data-efficient, and clinically interpretable.

## High level Core Pipeline (reference only)
1. Preprocess rs-fMRI (slice-time correction, motion correction, MNI152
   normalization, spatial smoothing, 0.01–0.1 Hz band-pass filtering).
2. Parcellate with Schaefer-200 (cortex) + Tian S1 (subcortex, incl. hippocampus)
   → 216 per-ROI BOLD time series.
3. Build dynamic functional connectivity graphs via sliding-window correlation.
4. Spatial GAT → Temporal Transformer → delayed global pooling → classifier.
5. Train with joint loss: Cross-Entropy + λ·InfoNCE (contrastive).
6. Explain with GB-IG (spatial + temporal attribution).
7. Serve via a web dashboard (upload, prediction, visualization, PDF report).

## Guardrails & Constraints
- **Research prototype only** — not a certified diagnostic tool; no real-time
  clinical deployment; outputs must never be presented as a medical diagnosis.
- **Data**: ADNI (ADNI-2, ADNI-3 phases) only, via proper registered academic
  access. No PHI beyond what ADNI provides; no re-identification attempts;
  respect ADNI data use agreements.
- **Interpretability is mandatory**: every prediction must ship with ROI/edge/
  time-window attributions grounded in known AD biomarkers (hippocampus,
  posterior cingulate cortex, DMN) — accuracy alone is not sufficient.
- **Data scarcity discipline**: prefer contrastive pretraining / regularization
  over architectures likely to overfit small clinical cohorts; report faithfulness,
  consistency, sparsity, and clinical relevance of explanations, not just accuracy.
- **Reproducibility**: fixed atlas (Schaefer-200 + Tian S1 = 216 ROIs), window
  size/step documented in seconds (scans resampled to a common TR),
  identical splits when benchmarking against ADMGCN.
- **Stack constraints**: open-source only — SPM12/DPARSF, PyTorch, PyTorch
  Geometric, NiBabel; web stack (React / FastAPI-Flask / PostgreSQL-SQLite).
- **Resource constraints**: standard GPU hardware (Google Colab Pro tier);
  total project budget ≤ Rs. 20,000; timeline May 2026 – March 2027.
- **Modularity**: keep preprocessing, graph construction, model, explainability,
  and visualization as independently testable components.

## Out of Scope
- Voxel-level modeling (ROI-level only, for tractability).
- Real-time/clinical-grade deployment, regulatory certification, EHR integration.
- Any modality beyond rs-fMRI + auxiliary sMRI/metadata/labels already in ADNI.

## Speical Notes 
- Do not on your own execute any scripts unless told to do so. If it has to be absolutely executed ask beforehand.
- See `Tasks.md` for the high-level task breakdown.
