# Training

Status: **pending** — no code exists in `src/training/` (empty); the working
training loop lives in the model component: `../model/train.md` (`train.py`).

## Planned scope (from Tasks.md / AGENTS.md)

- Run end-to-end training on real ADNI-2/ADNI-3 ROI time series (currently
  synthetic-only in `train.py`).
- Joint objective: `L_total = L_CE + λ·InfoNCE` (implemented in
  `../model/stgt_model_with_gcl.md`).
- Contrastive pretraining / regularization first, per the data-scarcity
  discipline, before large supervised fits.
- Fixed atlas (Schaefer-200), documented window size/step, reproducible splits.

## Current state

- `../model/train.py` provides the dataset abstraction, train/val loop, metrics,
  and checkpointing — but its two data loaders
  (`_load_subject_roi_timeseries`, `_load_subject_label`) are synthetic
  placeholders.
- To go live: swap in real ROI time series + ADNI diagnosis labels, scale up
  epochs/cohort size, and decide GPU/Colab orchestration.

## What remains

1. Real data loaders (replace the placeholders in `train.py`).
2. Train/val/test split management and checkpoint storage conventions.
3. Hyperparameter tuning (window/stride, λ, temperature, augmentation probs).
4. Optional: move/orchestrate training under `src/training/` once the pipeline
   stabilizes.
