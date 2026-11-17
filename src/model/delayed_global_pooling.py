"""
Stage 4a: Delayed global pooling
---------------------------------
The FIRST point in the pipeline where information is pooled across
windows or ROIs. Delaying pooling until after spatial and temporal
encoding preserves per-region / per-window detail -- important for subtle
MCI-stage signals and for interpretability.

Two attention-weighted readouts:
    1. Temporal : (B, T', N, D) -> (B, N, D)  per-ROI pooling over windows (masked)
    2. Spatial  : (B, N, D)     -> (B, D)     pooling over ROIs
The pooling weights are a secondary interpretability signal alongside GB-IG.
"""

import torch.nn as nn

from .attention_pooling import AttentionPooling


class DelayedGlobalPooling(nn.Module):

    def __init__(self, d_model: int):
        super().__init__()
        self.temporal_pool = AttentionPooling(d_model)  # collapses T'
        self.spatial_pool = AttentionPooling(d_model)   # collapses N

    def forward(self, x, mask=None):
        """
        Parameters
        ----------
        x    : (B, T', N, D)
        mask : (B, T') bool, True = real window; None = no padding

        Returns
        -------
        z_G            : (B, D)      graph-level embedding
        window_weights : (B, N, T')  per-ROI attention over windows (0 at padding)
        roi_weights    : (B, N)      attention over ROIs
        """
        B, T, N, _ = x.shape
        x_per_roi = x.permute(0, 2, 1, 3)  # (B, N, T', D)
        tmask = mask.unsqueeze(1).expand(B, N, T) if mask is not None else None
        roi_vectors, window_weights = self.temporal_pool(x_per_roi, tmask)  # (B, N, D)
        z_G, roi_weights = self.spatial_pool(roi_vectors)                   # (B, D)
        return z_G, window_weights, roi_weights
