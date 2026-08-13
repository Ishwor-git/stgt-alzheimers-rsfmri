# Model

The Spatiotemporal Graph Transformer (STGT) implemented as modular stages. Each
stage is an independently testable module (many ship with a `__main__` self-test
that runs the whole chain on synthetic data).

## Data flow (Stages 1–6)

```
ROI time series (N x T)                      # output of preprocessing + Schaefer-200
        │
        ▼
[1] dynamic_graph_construction   ──►  graph_sequence: list of PyG Data (one per window)
        │                              x:(N,win)  edge_index:(2,E)  edge_attr:(E,)
        ▼
[2] spatial_gat (GATv2, shared)   ──►  (T', N, d_model)      spatial embeddings
        ▼
[3] temporal_transformer (per ROI)──►  (T', N, d_model)      temporally contextualized
        ▼
[4] pooling_classifier            ──►  probs [NC,MCI,AD], z_G, window/roi weights
        ▼
[5] stgt_model_with_gcl           ──►  L_total = L_CE + λ·L_InfoNCE   (contrastive)
        ▼
[6] gbig_explainability           ──►  ROI / window / edge attributions + JSON report
```

## File index

| Source | Stage | Doc |
|---|---|---|
| `dynamic_graph_construction.py` | 1 | [dynamic_graph_construction.md](dynamic_graph_construction.md) |
| `spatial_gat.py` | 2 | [spatial_gat.md](spatial_gat.md) |
| `temporal_transformer.py` | 3 | [temporal_transformer.md](temporal_transformer.md) |
| `pooling_classifier.py` | 4 | [pooling_classifier.md](pooling_classifier.md) |
| `stgt_model_with_gcl.py` | 5 (+ 2–4 wrapper) | [stgt_model_with_gcl.md](stgt_model_with_gcl.md) |
| `gbig_explainability.py` | 6 | [gbig_explainability.md](gbig_explainability.md) |
| `train.py` | training loop | [train.md](train.md) |

## Key design decisions

- **Dynamic graphs**: sliding-window Pearson connectivity (window 30, stride 5)
  instead of one static connectivity matrix.
- **Shared spatial GAT** across windows; **shared temporal Transformer** across
  ROIs (ROIs folded into the batch dim).
- **Delayed pooling**: nothing is pooled until Stage 4, preserving per-region and
  per-window identity for MCI-stage subtlety and for interpretability.
- **Contrastive regularizer**: InfoNCE on augmented graph views to fight
  overfitting on ADNI's small labeled sample.
- **GB-IG**: graph-based Integrated Gradients over node features and edge weights
  per window, with a zero baseline.

## Key hyperparameters (defaults)

`window_size=30`, `stride=5`, `top_k=10`, `d_model=32`, GAT hidden 64 / heads 4,
Transformer layers 2 / heads 4 / FF 128, `λ=0.5`, temp 0.5, dropout 0.2.

## Status

All stages run end-to-end on synthetic data (self-tests). Real ADNI integration
is **pending** — swap points are marked in each file (data loaders, ROI names,
real labels). Training / evaluation of the final model is pending real data.
