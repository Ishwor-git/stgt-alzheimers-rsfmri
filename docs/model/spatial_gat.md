# spatial_gat.py

Source: `src/model/spatial_gat.py` — **Stage 2**

## Purpose

Learn spatial relationships between ROIs within each graph snapshot. A **single
shared** two-layer GATv2 network is applied independently to every window's graph
so the spatial attention pattern generalizes across time rather than being
re-learned per window.

## Data flow

```
graph_sequence (list of Data, len T') ──► SpatialEncoderSequence (shared SpatialGAT)
        ──► embeddings (T', N, out_channels)
        ──► (optional) attentions: per-window GATv2 attention weights
```

## Classes

### SpatialGAT(nn.Module)

`__init__(in_channels, hidden_channels=64, out_channels=32, heads=4, dropout=0.2)`

| Param | Meaning |
|---|---|
| `in_channels` | node feature dim = `window_size` (raw BOLD segment) |
| `hidden_channels` | GATv2 hidden width (× `heads` on layer 1, concat) |
| `out_channels` | final embedding dim (averaged heads) |
| `heads` | attention heads |
| `dropout` | dropout p after activations |

- Uses **GATv2Conv** (more expressive scoring than original GAT) with
  `edge_dim=1` so functional-connectivity weights feed attention.
- Layer 1 concat heads → `hidden*heads`; Layer 2 avg heads → `out_channels`.
- `LayerNorm` + `ELU` + dropout after each layer.

`forward(x, edge_index, edge_attr, return_attention=False)`

| Input | Shape | Meaning |
|---|---|---|
| `x` | `(N, in_channels)` | node features of one snapshot |
| `edge_index` | `(2, E)` | connectivity |
| `edge_attr` | `(E,)` | connectivity weights (unsqueezed to `(E,1)`) |

- Returns `h_out (N, out_channels)`; if `return_attention=True` also
  `(attn_edge_index, attn_weights)` from the final layer (used for
  interpretability).

### SpatialEncoderSequence(nn.Module)

`__init__(in_channels, hidden_channels=64, out_channels=32, heads=4)` — wraps a
single `SpatialGAT`.

`forward(graph_sequence, return_attention=False)`

- Iterates snapshots through the shared GAT, stacks results.
- Returns `embeddings (T', N, out_channels)`; optionally `attentions` (list of
  per-window attention tuples). **No pooling** — feeds Stage 3 directly.

## Dependencies

`torch`, `torch.nn`, `torch.nn.functional`, `torch_geometric.nn.GATv2Conv`,
`torch_geometric.data.Data/Batch`, and `build_dynamic_graph_sequence` (self-test).

## Usage / self-test

`python src/model/spatial_gat.py` chains Stage 1→2 on synthetic data and prints
`(T', N, out_channels)` and attention shapes.

## Caveats

- Runs one snapshot at a time (no `Batch` batching in this module) — fine for a
  single subject, worth batching at training scale.
