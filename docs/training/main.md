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

## Pause and resume (`src/training/train.py`, `resume_state.py`, `interrupts.py`)

```bash
python -m src.training.train            # starts, or resumes a paused run
python -m src.training.train --fresh    # discards a paused run and starts from epoch 1
```

- **During training nothing is written to disk.** The best weights
  (by validation macro-F1) and a snapshot of the last finished epoch (model,
  optimizer, best-so-far, Python/NumPy/torch/CUDA RNG states, config) live in RAM.
- **Pause:** Ctrl+C or SIGTERM (`kill <pid>`). **Crash:** any Python error
  (e.g. CUDA out of memory). In all three cases the snapshot of the last
  *finished* epoch is written to `TrainConfig.resume_path`
  (`outputs/train_resume.pt`), then the interrupt/error is re-raised. A
  partly done epoch is redone on resume.
- **Resume:** running the script again loads that file and continues with the
  next epoch; the result is identical to an uninterrupted run (same batch
  order, augmentations and dropout). A failure after the last epoch (test
  pass, checkpoint save) resumes straight at the test step.
- **Changed settings:** resuming is refused with a list of the differences,
  except `epochs` (raise it to train longer) and `device`.
- **Finished run:** the final checkpoint is written once
  (`checkpoint_path`) and the resume file is deleted.
- **Not covered:** a hard kill (`kill -9`, OOM killer, power loss, Colab
  runtime disconnect) cannot run any save code; progress since the start of
  that run is lost.
- **Safety:** the file is written atomically (temp file + rename) and loaded
  with `torch.load(weights_only=True)`.
