"""
Stage 4b: Classification head
------------------------------
MLP mapping the graph-level embedding z_G to NC / MCI / AD LOGITS.
Softmax is applied only for reporting; `F.cross_entropy` must always
receive these logits directly.
"""

import torch.nn as nn

from stgt_common.constants.classes import NUM_CLASSES


class ClassificationHead(nn.Module):

    def __init__(self, d_model: int, hidden_dim: int = 64,
                 num_classes: int = NUM_CLASSES, dropout: float = 0.3):
        super().__init__()
        self.mlp = nn.Sequential(
            nn.Linear(d_model, hidden_dim),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(hidden_dim, num_classes),
        )

    def forward(self, z_G):
        """z_G: (B, d_model) -> logits (B, num_classes)"""
        return self.mlp(z_G)
