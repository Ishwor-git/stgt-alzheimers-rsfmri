# train.py

Source: `src/model/train.py` — **training loop**

## Purpose

End-to-end training script for STGT. Ties every stage together: builds Stage-1
graph sequences, runs the `STGTModel`, trains with the joint objective
`L_total = L_CE + λ·L_InfoNCE`, tracks train/validation metrics, and checkpoints
the best model (by validation accuracy). Currently runs on **synthetic data**;
real-ADNI swap points are explicitly marked.

## Data loading (placeholders — swap for real ADNI)

### TrainConfig (dataclass)

Groups every hyperparameter with defaults:

| Group | Fields |
|---|---|
| Data | `n_rois=200`, `n_timepoints=140`, `window_size=30`, `stride=5`, `top_k_edges=10` |
| Model | `d_model=32`, `gat_hidden=64`, `gat_heads=4`, `transformer_heads=4`, `transformer_layers=2`, `transformer_ff=128`, `classifier_hidden=64` |
| Optim | `lr=1e-3`, `weight_decay=1e-4` |
| Training | `epochs=5`, `batch_size=4`, `lambda_gcl=0.5`, `gcl_temperature=0.5`, `mask_prob=0.2`, `edge_drop_prob=0.2` |
| Split | `n_train_subjects=24`, `n_val_subjects=8`, `seed=0` |

### `_load_subject_roi_timeseries(subject_idx, cfg) -> np.ndarray (N, T)`

Placeholder: `rng.randn(n_rois, n_timepoints)`. **Swap** for e.g.
`np.load(f".../roi_timeseries/subject_{i}.npy")`.

### `_load_subject_label(subject_idx, cfg) -> int`

Placeholder: deterministic pseudo-random 0/1/2. **Swap** for ADNI diagnosis
lookup (e.g. from ADNIMERGE.csv), 0=NC, 1=MCI, 2=AD.

### `ADNISubjectDataset`

Wraps subject access. `__getitem__` builds the Stage-1 graph sequence on demand
and returns `(graph_sequence, label)`.

`iterate_batches(batch_size, shuffle=True)` — yields `(list[graph_sequences],
label_tensor)`; skips incomplete trailing batches with < 2 subjects (InfoNCE
needs negatives).

## Training loop

### run_epoch(model, dataset, cfg, optimizer=None)

- `optimizer` set → train mode (backprop + step); `None` → eval mode (no
  gradients, `gcl_loss = 0`).
- Train pass: per-batch `L_CE` (cross-entropy over stacked probs) +
  `λ·batch_info_nce_loss`, joint backward + Adam step.
- Collects predictions/labels/probs for metrics.
- Returns metrics dict: `loss`, `ce_loss`, `gcl_loss` + classification metrics.

### compute_classification_metrics(y_true, y_pred, y_probs)

Section 3.5.1 metrics:

| Metric | Detail |
|---|---|
| `accuracy` | accuracy_score |
| `precision`, `recall`, `f1` | macro-averaged over 3 classes |
| `auc_roc` | macro one-vs-rest; `nan` if < 2 classes present |
| `confusion_matrix` | 3×3 list |

### main(cfg)

- Seeds torch/numpy/random.
- Train/val split by contiguous subject-id ranges.
- Builds `STGTModel` + Adam optimizer.
- Per epoch: train epoch → val epoch → prints metrics → keeps best val-accuracy
  state.
- Saves best state to `stgt_best_model.pt`. Returns `(model, best_val_acc)`.

## Usage

Self-test config (fast, synthetic):

```
python src/model/train.py
```

The `__main__` uses a reduced config (`n_timepoints=100`, `window_size=20`,
`stride=10`, `epochs=3`, small cohorts). The docstring notes restoring
`n_timepoints=140`, `window_size=30`, `stride=5`, and larger cohorts/epochs for
real training.

## Dependencies

`random`, `dataclasses`, `numpy`, `torch`, `torch.nn.functional`,
`sklearn.metrics`, plus `build_dynamic_graph_sequence`, `STGTModel`,
`batch_info_nce_loss`.

## Caveats

- Entirely synthetic until the two `_load_subject_*` functions are replaced.
- Single-process, in-memory checkpoints; no GPU/Colab orchestration yet.
- Batch size 4 is small; InfoNCE quality depends on batch size (see
  `stgt_model_with_gcl.md`).
