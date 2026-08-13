# temporal_transformer.py

Source: `src/model/temporal_transformer.py` — **Stage 3**

## Purpose

Model how each ROI's representation **evolves across time windows**. For every
ROI independently, its sequence across the T′ windows is passed through a
Transformer encoder (multi-head self-attention + sinusoidal positional encoding
+ residuals). The same Transformer weights are shared across all ROIs so the
model learns one generalized temporal pattern.

## Data flow

```
embeddings (T', N, D)  ──► permute to (N, T', D)  (ROIs → batch dim)
       ──► PositionalEncoding ──► TransformerEncoder
       ──► permute back ──► out (T', N, D)        (shape preserved, no pooling)
```

## Classes

### PositionalEncoding(nn.Module)

`__init__(d_model, max_len=500)` — standard sinusoidal PE (Vaswani et al.),
stored as a non-trainable buffer `(1, max_len, d_model)`.

`forward(x)` — `x: (batch, T', d_model)` → adds `pe[:, :x.size(1), :]`.

### TemporalTransformer(nn.Module)

`__init__(d_model=32, nhead=4, num_layers=2, dim_feedforward=128, dropout=0.2, max_len=500)`

| Param | Meaning |
|---|---|
| `d_model` | must equal Stage 2 `out_channels` |
| `nhead` | attention heads |
| `num_layers` | encoder layers |
| `dim_feedforward` | FFN width |
| `dropout` | dropout p |
| `max_len` | PE capacity |

- `nn.TransformerEncoderLayer` with `batch_first=True`, GELU activation,
  post-norm (matches the LayerNorm(h + MHA(h)) design).

`forward(x, return_attention=False)`

| Input | Shape | Meaning |
|---|---|---|
| `x` | `(T', N, D)` | Stage 2 output |

- Asserts `D == d_model`.
- ROIs folded into the batch dimension: `(T', N, D) → (N, T', D)`, encoded in one
  pass, permuted back.
- Returns `out (T', N, D)`; if `return_attention=True` also a list of per-layer
  `(N, nhead, T', T')` attention tensors (feeds the temporal-attention
  interpretability output). In that mode layers are stepped manually.

## Dependencies

`math`, `torch`, `torch.nn`, plus `build_dynamic_graph_sequence` and
`SpatialEncoderSequence` for the self-test.

## Usage / self-test

`python src/model/temporal_transformer.py` chains Stages 1→2→3 on synthetic data
and asserts the output shape equals the input shape (no pooling yet).

## Caveats

- Folding all ROIs into the batch makes one subject's T′-length sequences a
  single batch of N=200 — memory scales with ROIs; consider chunking at scale.
