"""
Attention-weighted pooling
---------------------------
Learns a scalar score per item (per window or per ROI) with a small MLP,
normalises the scores with softmax, and returns the weighted sum. The
softmax weights are directly interpretable ("the model relied on windows
7 and 12"). Masked items (padding) receive exactly zero weight.
"""

import torch
import torch.nn as nn
import torch.nn.functional as F


class AttentionPooling(nn.Module):

    def __init__(self, d_model: int, hidden_dim: int = 32):
        super().__init__()
        self.score_fn = nn.Sequential(
            nn.Linear(d_model, hidden_dim),
            nn.Tanh(),
            nn.Linear(hidden_dim, 1),
        )

    def forward(self, x, mask=None):
        """
        Parameters
        ----------
        x    : (..., num_items, d_model)
        mask : (..., num_items) bool, True = valid item; None = all valid.
               Every row must contain at least one valid item.

        Returns
        -------
        pooled  : (..., d_model)   weighted-sum representation
        weights : (..., num_items) softmax attention weights
        """
        scores = self.score_fn(x).squeeze(-1)
        if mask is not None:
            scores = scores.masked_fill(~mask, float("-inf"))
        weights = F.softmax(scores, dim=-1)
        pooled = torch.sum(x * weights.unsqueeze(-1), dim=-2)
        return pooled, weights
