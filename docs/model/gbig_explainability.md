# gbig_explainability.py

Source: `src/model/gbig_explainability.py` — **Stage 6: Graph-Based Integrated Gradients (GB-IG)**

## Purpose

Attribute a model prediction back to (1) individual ROIs, (2) individual
functional connections (edges), and (3) individual time windows, using Integrated
Gradients adapted to graph sequences. Because the input is a sequence of graphs,
IG interpolates node features and edge weights at every window while keeping
graph topology (`edge_index`) fixed — hence "Graph-Based".

Output feeds the clinical report and visualization dashboard formats.

## ROI name lookup

`KNOWN_ROI_NAMES` maps a handful of well-known ROIs to clinical names
(Hippocampus, Posterior Cingulate Cortex, Precuneus, Angular Gyrus, Entorhinal
Cortex); everything else falls back to `ROI_<id>`. **Placeholder** — the real
system loads Schaefer-200 labels from the atlas metadata DB.

- `roi_name(idx) -> str`

## Functions

### make_baseline_sequence(graph_sequence)

Builds the IG "no signal" baseline: same `edge_index` (topology), but `x` and
`edge_attr` zeroed. Returns `list[Data]`.

### interpolate_sequence(graph_sequence, baseline_sequence, alpha)

Linear interpolation `base + alpha·(input − base)` of `x` and `edge_attr` per
window (both `requires_grad_`); `edge_index` fixed. Returns `list[Data]`.

### graph_integrated_gradients(model, graph_sequence, target_class=None, steps=30)

| Param | Meaning |
|---|---|
| `model` | trained `STGTModel` (set to eval) |
| `graph_sequence` | subject's Stage-1 sequence |
| `target_class` | class index to explain (0/1/2); `None` → model's predicted class |
| `steps` | interpolation steps (Riemann-sum resolution) |

Algorithm:
1. Build baseline; if `target_class is None`, run one no-grad forward to get the
   argmax class.
2. For each `alpha = step/steps`: interpolate, forward, take gradient of the
   target-class probability w.r.t. every window's `x` and `edge_attr`
   (`torch.autograd.grad`), accumulate.
3. Multiply averaged gradients by `(input − baseline)` per IG formula.

Returns:

| Return | Shape | Meaning |
|---|---|---|
| `node_importance` | `(T', N)` | per-ROI, per-window |IG| summed over features |
| `edge_importance` | `list len T'` | per-window edge scores `(E_t,)` aligned with that window's `edge_index` |
| `target_class` | `int` | the class actually explained |

### build_explainability_report(graph_sequence, node_importance, edge_importance, prediction, patient_id="ADNI_001", top_k_rois=3, top_k_windows=2, top_k_edges=2)

Aggregates raw GB-IG into the Section 4.3 JSON formats:

| Output key | Produces |
|---|---|
| `roi_importance_map` | `top_rois`: name + normalized importance |
| `temporal_attention_output` | `important_time_windows` |
| `connectivity_importance_output` | `top_connections` (undirected (src,dst) aggregation over time) |
| `clinical_report` | patient_id, diagnosis, confidence, top ROI, status |
| `visualization_dashboard_output` | list of visualization artifacts |

All scores normalized to [0,1] by their max (+ε).

## Dependencies

`copy`, `numpy`, `torch`, `torch.nn.functional`, `torch_geometric.data.Data`,
plus `build_dynamic_graph_sequence` and `STGTModel`.

## Usage / self-test

`python src/model/gbig_explainability.py` runs Stages 1→4→6 on synthetic data and
prints the full JSON report (`json.dumps(report, indent=2)`).

## Caveats

- `steps` is a speed/accuracy trade-off; 20–30 is a prototype default.
- O(`, steps×windows`) forward+backward passes — the bottleneck of the pipeline;
  batching/interpolation caching is a future optimization.
- ROI names are placeholder (5 known ROIs) until the real Schaefer-200 atlas
  labels are wired in.
