"""
Stage 4: Delayed Global Pooling + Classification Head
-------------------------------------------------------
Consumes the output of Stage 3 (temporal_transformer.py): a tensor of
shape (T', N, D) -- T' time windows, N ROIs, D-dim spatiotemporal
embedding per ROI per window.

This is the FIRST point in the pipeline where information is pooled
across nodes and/or time. Delaying pooling to this final stage (rather
than pooling immediately after the GAT, as many static-graph models
do) preserves fine-grained per-region and per-window detail all the
way through spatial and temporal encoding -- important for catching
subtle MCI-stage signals that a naive early-pooling model would blur.

Pooling happens in two steps:
    1. Temporal readout : (T', N, D) -> (N, D)   collapse across windows
    2. Spatial  readout : (N, D)    -> (D,)      collapse across ROIs
Both use attention-weighted pooling (a learned weighted average) so
the model can tell you which windows / which ROIs it leaned on most --
these pooling weights double as part of the interpretability signal
alongside GB-IG (Section 3.3.4).

Output of this stage: class probabilities (NC / MCI / AD).
"""

import torch
import torch.nn as nn
import torch.nn.functional as F

from dynamic_graph_construction import build_dynamic_graph_sequence
from spatial_gat import SpatialEncoderSequence
from temporal_transformer import TemporalTransformer


# ---------------------------------------------------------------------
# 1. Attention-weighted pooling (generic, reused for both readouts)
# ---------------------------------------------------------------------
class AttentionPooling(nn.Module):
    """
    Learns a scalar importance score per item (per-ROI or per-window)
    via a small MLP, normalizes with softmax, and returns the weighted
    sum. This is more informative than plain mean-pooling because the
    softmax weights themselves are directly interpretable (e.g. "the
    model relied heavily on windows 7 and 12" or "on the hippocampus").
    """

    def __init__(self, d_model: int, hidden_dim: int = 32):
        super().__init__()
        self.score_fn = nn.Sequential(
            nn.Linear(d_model, hidden_dim),
            nn.Tanh(),
            nn.Linear(hidden_dim, 1),
        )

    def forward(self, x):
        """
        x : (..., num_items, d_model)

        Returns
        -------
        pooled  : (..., d_model)         weighted-sum representation
        weights : (..., num_items)       softmax attention weights
        """
        scores = self.score_fn(x).squeeze(-1)        # (..., num_items)
        weights = F.softmax(scores, dim=-1)           # (..., num_items)
        pooled = torch.sum(x * weights.unsqueeze(-1), dim=-2)  # (..., d_model)
        return pooled, weights


# ---------------------------------------------------------------------
# 2. Delayed global pooling: temporal readout, then spatial readout
# ---------------------------------------------------------------------
class DelayedGlobalPooling(nn.Module):
    """
    Two-stage readout applied to the (T', N, D) spatiotemporal tensor.
    Stage A pools each ROI's own window sequence into one vector per
    ROI (giving the Temporal Attention Output, Section 4.3.2). Stage B
    pools across the 200 ROI vectors into a single graph-level
    embedding z_G (giving the ROI Importance signal, Section 4.3.1,
    as a secondary/complementary signal to GB-IG).
    """

    def __init__(self, d_model: int):
        super().__init__()
        self.temporal_pool = AttentionPooling(d_model)  # collapses over T'
        self.spatial_pool = AttentionPooling(d_model)   # collapses over N

    def forward(self, x):
        """
        x : (T', N, D)

        Returns
        -------
        z_G              : (D,)      final graph-level embedding
        window_weights   : (N, T')   per-ROI attention over time windows
        roi_weights      : (N,)      attention over ROIs (pooled across time)
        """
        T_prime, N, D = x.shape

        # --- Stage A: collapse the time dimension, per ROI ---
        # reshape (T', N, D) -> (N, T', D) so pooling is over T' per ROI
        x_per_roi = x.permute(1, 0, 2)  # (N, T', D)
        roi_vectors, window_weights = self.temporal_pool(x_per_roi)
        # roi_vectors: (N, D) -- one temporally-pooled vector per ROI
        # window_weights: (N, T') -- which windows mattered, per ROI

        # --- Stage B: collapse the ROI dimension ---
        z_G, roi_weights = self.spatial_pool(roi_vectors)
        # z_G: (D,) graph-level embedding
        # roi_weights: (N,) which ROIs mattered most overall

        return z_G, window_weights, roi_weights


# ---------------------------------------------------------------------
# 3. Classification head
# ---------------------------------------------------------------------
class ClassificationHead(nn.Module):
    """MLP + softmax mapping the graph-level embedding to NC/MCI/AD."""

    def __init__(self, d_model: int, hidden_dim: int = 64, num_classes: int = 3):
        super().__init__()
        self.mlp = nn.Sequential(
            nn.Linear(d_model, hidden_dim),
            nn.ReLU(),
            nn.Dropout(0.3),
            nn.Linear(hidden_dim, num_classes),
        )

    def forward(self, z_G):
        logits = self.mlp(z_G)
        return logits  # apply softmax outside (e.g. in loss / prediction step)


# ---------------------------------------------------------------------
# 4. Full Stage 4 module: pooling + classification combined
# ---------------------------------------------------------------------
class DiagnosisHead(nn.Module):
    """
    Wraps DelayedGlobalPooling + ClassificationHead into one module,
    matching Section 3.3.3's "readout -> MLP -> softmax" pipeline.
    """

    CLASS_NAMES = ["NC", "MCI", "AD"]

    def __init__(self, d_model: int, hidden_dim: int = 64):
        super().__init__()
        self.pooling = DelayedGlobalPooling(d_model)
        self.classifier = ClassificationHead(d_model, hidden_dim, num_classes=3)

    def forward(self, x):
        """
        x : (T', N, D)  output of Stage 3 for one subject

        Returns
        -------
        probs           : (3,)     softmax probabilities [NC, MCI, AD]
        z_G             : (D,)     graph-level embedding (also used
                                    downstream for GCL / InfoNCE loss)
        window_weights  : (N, T')  interpretability signal
        roi_weights     : (N,)     interpretability signal
        """
        z_G, window_weights, roi_weights = self.pooling(x)
        logits = self.classifier(z_G)
        probs = F.softmax(logits, dim=-1)
        return probs, z_G, window_weights, roi_weights

    def predict(self, x):
        """Convenience method returning a human-readable prediction dict."""
        probs, z_G, window_weights, roi_weights = self.forward(x)
        pred_idx = torch.argmax(probs).item()
        return {
            "prediction": self.CLASS_NAMES[pred_idx],
            "confidence": {
                name: round(probs[i].item(), 4)
                for i, name in enumerate(self.CLASS_NAMES)
            },
        }


# ---------------------------------------------------------------------
# 5. Self-test: chain Stage 1 -> 2 -> 3 -> 4 (full forward pass)
# ---------------------------------------------------------------------
if __name__ == "__main__":
    import numpy as np

    torch.manual_seed(0)
    np.random.seed(0)

    N_ROIS = 200
    T_TIMEPOINTS = 140
    WINDOW_SIZE = 30
    STRIDE = 5
    D_MODEL = 32

    # --- Stage 1 ---
    synthetic_roi_ts = np.random.randn(N_ROIS, T_TIMEPOINTS)
    graph_sequence = build_dynamic_graph_sequence(
        synthetic_roi_ts, window_size=WINDOW_SIZE, stride=STRIDE, top_k=10,
    )

    # --- Stage 2 ---
    spatial_encoder = SpatialEncoderSequence(
        in_channels=WINDOW_SIZE, hidden_channels=64, out_channels=D_MODEL, heads=4,
    )
    spatial_embeddings = spatial_encoder(graph_sequence)

    # --- Stage 3 ---
    temporal_transformer = TemporalTransformer(
        d_model=D_MODEL, nhead=4, num_layers=2, dim_feedforward=128,
    )
    temporal_embeddings = temporal_transformer(spatial_embeddings)

    # --- Stage 4 ---
    diagnosis_head = DiagnosisHead(d_model=D_MODEL, hidden_dim=64)
    probs, z_G, window_weights, roi_weights = diagnosis_head(temporal_embeddings)

    print(f"Stage 4 input shape (T', N, D): {temporal_embeddings.shape}")
    print(f"\nGraph-level embedding z_G shape: {z_G.shape}")
    print(f"Window-attention weights shape (N, T'): {window_weights.shape}")
    print(f"ROI-attention weights shape (N,): {roi_weights.shape}")
    print(f"\nClass probabilities: {probs.tolist()}")
    print(f"Probabilities sum to 1: {torch.isclose(probs.sum(), torch.tensor(1.0))}")

    print("\n--- Full prediction dict (matches Section 4.1 output format) ---")
    print(diagnosis_head.predict(temporal_embeddings))

    print("\n--- Top-5 most attended ROIs (interpretability preview) ---")
    top5 = torch.topk(roi_weights, k=5)
    for rank, (idx, w) in enumerate(zip(top5.indices.tolist(), top5.values.tolist()), 1):
        print(f"  {rank}. ROI #{idx}  attention={w:.4f}")
