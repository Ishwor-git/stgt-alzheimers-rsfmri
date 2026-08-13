# pooling_classifier.py

Source: `src/model/pooling_classifier.py` — **Stage 4**

## Purpose

The **first** point where the (T′, N, D) spatiotemporal tensor is pooled across
nodes/time. Delaying pooling to this final stage preserves per-region and
per-window detail through spatial and temporal encoding — important for subtle
MCI-stage signals. Pooling is attention-weighted, so the learned weights double
as interpretability signals. Ends in an NC/MCI/AD classifier.

## Data flow

```
(T', N, D)
    │ DelayedGlobalPooling
    │   Stage A: temporal readout over T' per ROI  → roi_vectors (N, D), window_weights (N, T')
    │   Stage B: spatial  readout over N           → z_G (D,), roi_weights (N,)
    ▼
ClassificationHead(z_G) → logits → softmax → probs [NC, MCI, AD]
```

## Classes

### AttentionPooling(nn.Module)

Learns a scalar importance per item via a small MLP, softmax-normalizes, returns
the weighted sum — more informative than mean pooling, and the weights are
directly interpretable.

`__init__(d_model, hidden_dim=32)` — `Linear(d,32) → Tanh → Linear(32,1)`.

`forward(x)` — `x: (..., num_items, d_model)` → `(pooled (..., d_model),
weights (..., num_items))`.

### DelayedGlobalPooling(nn.Module)

`__init__(d_model)` — wraps two `AttentionPooling`s.

`forward(x)` — `x: (T', N, D)`:

| Return | Shape | Meaning |
|---|---|---|
| `z_G` | `(D,)` | graph-level embedding |
| `window_weights` | `(N, T')` | per-ROI attention over windows |
| `roi_weights` | `(N,)` | overall attention over ROIs |

Internally permutes to `(N, T', D)` for the temporal readout, then pools `(N, D)`
over ROIs.

### ClassificationHead(nn.Module)

`__init__(d_model, hidden_dim=64, num_classes=3)` — `Linear→ReLU→Dropout(0.3)→
Linear(num_classes)`.

`forward(z_G)` → raw logits (softmax applied outside).

### DiagnosisHead(nn.Module)

`__init__(d_model, hidden_dim=64)` — combines `DelayedGlobalPooling` +
`ClassificationHead`. `CLASS_NAMES = ["NC", "MCI", "AD"]`.

`forward(x)` → `(probs (3,), z_G (D,), window_weights (N, T'), roi_weights (N,))`.

`predict(x)` → dict `{"prediction": "NC"|"MCI"|"AD", "confidence": {class: prob}}`.

## Dependencies

`torch`, `torch.nn`, `torch.nn.functional`, plus Stages 1–3 modules for the
self-test.

## Usage / self-test

`python src/model/pooling_classifier.py` runs Stages 1→4 on synthetic data,
prints probabilities, the full `predict()` dict, and the top-5 attended ROIs.

## Caveats

- Softmax over a single subject's windows/ROIs is a valid-but-naive attention
  form; fine for the prototype.
- Top-5 ROI ids are indexes (not Schaefer names) until the atlas lookup lands
  (`KNOWN_ROI_NAMES` in `gbig_explainability.py` is a placeholder).
