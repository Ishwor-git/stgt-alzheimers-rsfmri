# stgt_model_with_gcl.py

Source: `src/model/stgt_model_with_gcl.py` — **Part A: unified STGT model (Stages 2–4); Part B: Stage 5 Graph Contrastive Learning (GCL / InfoNCE)**

## Purpose

Part A wraps Stages 2–4 into one end-to-end `STGTModel` so a subject's
`graph_sequence` runs through a single call. Part B adds a self-supervised
contrastive regularizer (InfoNCE) that augments each subject's graph sequence
twice, treats the pair as positive, other subjects as negatives, and is added to
the classification loss:

```
L_total = L_CE + λ · L_InfoNCE
```

This improves generalization on ADNI's small labeled sample.

## Part A — STGTModel(nn.Module)

`__init__(window_size, gat_hidden=64, d_model=32, gat_heads=4,
transformer_heads=4, transformer_layers=2, transformer_ff=128,
classifier_hidden=64, dropout=0.2)`

| Param | Meaning |
|---|---|
| `window_size` | GAT `in_channels` = raw BOLD segment length |
| `gat_hidden` | GAT hidden width |
| `d_model` | GAT out == Transformer `d_model` |
| `gat_heads` / `transformer_heads` / `transformer_layers` / `transformer_ff` | per-stage |
| `classifier_hidden` | head hidden dim |
| `dropout` | dropout p |

Contains `spatial_encoder` (SpatialEncoderSequence), `temporal_encoder`
(TemporalTransformer), `pooling` (DelayedGlobalPooling), `classifier`
(ClassificationHead, 3 classes). `CLASS_NAMES = ["NC", "MCI", "AD"]`.

### encode(graph_sequence)

Runs Stages 2–3 + pooling (no classifier). Returns `(z_G (D,), window_weights
(N, T'), roi_weights (N,))`. Used by both classification and the contrastive
loss (same encoder).

### forward(graph_sequence)

Full pass → `(probs (3,), z_G, window_weights, roi_weights)`.

### predict(graph_sequence)

→ `{"prediction", "confidence": {NC/MCI/AD: prob}}`.

## Part B — GCL with InfoNCE

### augment_graph_sequence(graph_sequence, mask_prob=0.2, edge_drop_prob=0.2)

Creates an augmented **copy** of a subject's graph sequence (two calls produce a
positive pair). Per snapshot:

1. **Node feature masking** — zero a `mask_prob` fraction of each ROI's feature
   vector (`x * (rand > mask_prob)`).
2. **Edge perturbation** — drop a `edge_drop_prob` fraction of edges.

Returns `list[Data]`.

### info_nce_loss(z_anchor, z_positive, z_negatives, temperature=0.5)

| Param | Shape | Meaning |
|---|---|---|
| `z_anchor` | `(D,)` | first view embedding |
| `z_positive` | `(D,)` | second view embedding |
| `z_negatives` | `(M, D)` | other subjects' embeddings |
| `temperature` | float | InfoNCE τ |

Embeds are L2-normalized; computes
`-log( exp(sim(z_i,z_i⁺)/τ) / Σ_j exp(sim(z_i,z_j)/τ) )` via cross-entropy over
`[positive; negatives]` logits. Returns scalar loss.

### batch_info_nce_loss(model, batch_graph_sequences, temperature=0.5, mask_prob=0.2, edge_drop_prob=0.2)

Batch-averaged InfoNCE: for each subject builds two augmented views, encodes both
(`model.encode`, gradients flow), uses every other subject's first view as
negatives. Requires `batch_size ≥ 2`. Returns mean scalar.

## Dependencies

`copy`, `random`, `torch`, `torch.nn`, `torch.nn.functional`,
`torch_geometric.data.Data`, plus Stages 1–4 modules.

## Usage / self-test

`python src/model/stgt_model_with_gcl.py` builds a synthetic batch of 4 subjects,
computes `L_CE`, `L_InfoNCE`, `L_total`, does a backward/optimizer step, and
prints a sample prediction.

## Caveats

- Negatives are intra-batch only (no memory bank / queue) — small-batch
  negatives are a known limitation to revisit at scale.
- Augmentation probabilities (0.2) are defaults; tune on validation.
