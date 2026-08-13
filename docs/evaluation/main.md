# Evaluation

Status: **pending** — no evaluation code exists yet (`src/evaluation/` is empty).

## Planned scope (from Tasks.md / AGENTS.md)

- Compute Accuracy, Precision, Recall, Specificity, F1, AUC-ROC, confusion
  matrix on held-out ADNI subjects.
- Benchmark **STGT against the ADMGCN baseline** on identical data splits
  (fixed Schaefer-200 atlas, documented window size/step).
- Compare interpretability quality against ADMGCN's limited explainability.

## Where parts already live

- Classification metrics (`accuracy`, `precision`, `recall`, `f1`, `auc_roc`,
  `confusion_matrix`) are implemented as `compute_classification_metrics()` in
  `../model/train.md` and used by the training loop.
- Explainability outputs (ROI/window/edge attributions) are produced by
  `../model/gbig_explainability.md`.

## What remains

1. Dataset/benchmark harness with **identical splits** across models.
2. ADMGCN baseline implementation.
3. Explainability evaluation: faithfulness, consistency, sparsity, and clinical
   relevance against known AD biomarkers (hippocampus, posterior cingulate,
   DMN).
