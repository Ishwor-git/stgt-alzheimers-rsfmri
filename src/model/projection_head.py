"""
Projection head for graph contrastive learning
-----------------------------------------------
Small MLP mapping the graph-level embedding z_G into the space where the
contrastive (NT-Xent) loss is computed. Following SimCLR / GraphCL, the
loss acts on this projection rather than on z_G itself, so the invariance
it enforces does not strip information the classifier needs from z_G.
Used only during training.
"""

import torch.nn as nn


class ProjectionHead(nn.Module):

    def __init__(self, d_model: int, proj_dim: int = 32):
        super().__init__()
        self.mlp = nn.Sequential(
            nn.Linear(d_model, d_model),
            nn.ReLU(),
            nn.Linear(d_model, proj_dim),
        )

    def forward(self, z):
        """z: (B, d_model) -> (B, proj_dim)"""
        return self.mlp(z)
