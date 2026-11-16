"""
Spatiotemporal Graph Transformer (STGT)
----------------------------------------
End-to-end model combining
    Stage 2  SpatialEncoderSequence (shared GATv2 over every window)
    Stage 3  TemporalTransformer    (shared over every ROI's window sequence)
    Stage 4  DelayedGlobalPooling + ClassificationHead
plus a ProjectionHead used only by the contrastive loss during training.

Stage 1 (graph construction, src/graph/) is a fixed data-preparation step
and stays outside this module.

`forward` returns LOGITS. Apply softmax only to obtain probabilities for
reporting; `F.cross_entropy` must receive the logits directly.
"""

import torch.nn as nn

from .classification_head import ClassificationHead
from .delayed_global_pooling import DelayedGlobalPooling
from .projection_head import ProjectionHead
from .spatial_encoder import SpatialEncoderSequence
from .temporal_transformer import TemporalTransformer


class STGTModel(nn.Module):

    def __init__(
        self,
        window_size: int,          # GAT in_channels = window length in volumes
        gat_hidden: int = 64,
        d_model: int = 32,         # GAT out_channels == Transformer d_model
        gat_heads: int = 4,
        transformer_heads: int = 4,
        transformer_layers: int = 2,
        transformer_ff: int = 128,
        classifier_hidden: int = 64,
        dropout: float = 0.2,
        proj_dim: int = 32,
    ):
        super().__init__()
        self.spatial_encoder = SpatialEncoderSequence(
            in_channels=window_size,
            hidden_channels=gat_hidden,
            out_channels=d_model,
            heads=gat_heads,
            dropout=dropout,
        )
        self.temporal_encoder = TemporalTransformer(
            d_model=d_model,
            nhead=transformer_heads,
            num_layers=transformer_layers,
            dim_feedforward=transformer_ff,
            dropout=dropout,
        )
        self.pooling = DelayedGlobalPooling(d_model)
        self.classifier = ClassificationHead(d_model, classifier_hidden)
        self.projector = ProjectionHead(d_model, proj_dim)  # contrastive loss only
        self.d_model = d_model

    def encode(self, graph_sequences):
        """
        Parameters
        ----------
        graph_sequences : list[Data] (one subject) or list[list[Data]] (batch)

        Returns
        -------
        z_G            : (B, D)      graph-level embedding
        window_weights : (B, N, T')  pooling attention over windows
        roi_weights    : (B, N)      pooling attention over ROIs
        mask           : (B, T')     True for real (non-padded) windows
        """
        spatial_emb, mask = self.spatial_encoder(graph_sequences)
        temporal_emb = self.temporal_encoder(spatial_emb, mask)
        z_G, window_weights, roi_weights = self.pooling(temporal_emb, mask)
        return z_G, window_weights, roi_weights, mask

    def forward(self, graph_sequences):
        """Returns logits (B, C), z_G (B, D), window_weights (B, N, T'), roi_weights (B, N)."""
        z_G, window_weights, roi_weights, _ = self.encode(graph_sequences)
        return self.classifier(z_G), z_G, window_weights, roi_weights

    def project(self, z_G):
        """Contrastive projection: (B, D) -> (B, proj_dim)."""
        return self.projector(z_G)
