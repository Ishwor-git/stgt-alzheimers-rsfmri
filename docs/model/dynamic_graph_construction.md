# dynamic_graph_construction.py

Source: `src/model/dynamic_graph_construction.py` — **Stage 1**

## Purpose

Convert a subject's ROI-wise BOLD time series (N×T) into a **sequence** of
dynamic functional-connectivity graphs using a sliding-window approach. This is
the chronnectome representation that distinguishes STGT from static-connectivity
baselines.

## Data flow

```
roi_timeseries (N, T)
    │ sliding_windows(window_size, stride)
    ▼
list of windows (N, window_size)
    │ compute_connectivity → (N, N) Pearson corr, diagonal zeroed
    │ connectivity_to_edges(top_k)  → sparse top-k edges per node
    ▼
graph_sequence: list[torch_geometric.data.Data]
    x:(N, window_size)  edge_index:(2, E)  edge_attr:(E,)
```

## Functions

### sliding_windows(roi_timeseries, window_size, stride)

| Param | Type | Meaning |
|---|---|---|
| `roi_timeseries` | `np.ndarray (N, T)` | per-ROI BOLD signal |
| `window_size` | `int` | volumes per window (e.g. 30) |
| `stride` | `int` | step between windows (e.g. 5) |

- Raises `ValueError` if `window_size > T`.
- Returns `list[np.ndarray (N, window_size)]` — overlapping windows.

### compute_connectivity(window, method="pearson")

| Param | Type | Meaning |
|---|---|---|
| `window` | `np.ndarray (N, window_size)` | one windowed segment |
| `method` | `str` | `"pearson"` only (others raise `NotImplementedError`) |

- `np.corrcoef` → `(N, N)`; NaN→0; diagonal zeroed.
- Returns `conn` ∈ [-1, 1].

### connectivity_to_edges(conn, top_k=10, use_abs=True)

| Param | Type | Meaning |
|---|---|---|
| `conn` | `np.ndarray (N, N)` | dense connectivity |
| `top_k` | `int` | strongest neighbors kept per node |
| `use_abs` | `bool` | rank by \|correlation\| (keeps strong anti-correlations) |

- For each node keeps its `top_k` strongest neighbors (`argsort` desc).
- Returns `(edge_index, edge_attr)` = `(np.int64 (2, E), np.float32 (E,))`.

### build_dynamic_graph_sequence(roi_timeseries, window_size=30, stride=5, top_k=10, connectivity_method="pearson")

Full Stage-1 pipeline for one subject. Returns `list[Data]` of length T′
(number of windows). Node features = raw windowed BOLD segment.

## Dependencies

`numpy`, `torch`, `torch_geometric.data.Data`.

## Usage / self-test

`python src/model/dynamic_graph_construction.py` builds a synthetic
`(200, 140)` time series (Schaefer-200, 140 volumes) and prints snapshot shapes.

## Caveats

- Synthetic data only; the self-test notes where real preprocessing output
  (nilearn / DPARSF / SPM12 + Schaefer-200) plugs in.
- Sliding-window + top-k params (30/5/10) are defaults to revisit on real data.
