"""
Stage 2a: Spatial Graph Attention Network (GAT)
------------------------------------------------
Two-layer GATv2 that encodes a (possibly batched) graph into ROI-level
embeddings, using the functional-connectivity weight of each edge as a
1-d edge feature.

    layer 1: GATv2Conv, `heads` heads concatenated -> LayerNorm -> ELU -> dropout
    layer 2: GATv2Conv, `heads` heads averaged     -> LayerNorm -> ELU

Note: GATv2Conv adds a self-loop per node by default (its edge feature is
the mean of the node's incoming edge weights). Attention weights returned
with `return_attention=True` therefore include one self-loop per node.

Applying this module across windows / subjects is handled by
SpatialEncoderSequence (spatial_encoder.py).
"""

import torch.nn as nn
import torch.nn.functional as F
from torch_geometric.nn import GATv2Conv


class SpatialGAT(nn.Module):

    def __init__(
        self,
        in_channels: int,      # window length in volumes (raw BOLD features per ROI)
        hidden_channels: int = 64,
        out_channels: int = 32,
        heads: int = 4,
        dropout: float = 0.2,
    ):
        super().__init__()

        # Layer 1: multi-head attention, heads concatenated -> hidden_channels * heads
        self.gat1 = GATv2Conv(
            in_channels=in_channels,
            out_channels=hidden_channels,
            heads=heads,
            dropout=dropout,
            edge_dim=1,          # functional-connectivity weight as edge feature
            concat=True,
        )

        # Layer 2: heads averaged (concat=False) -> out_channels embedding
        self.gat2 = GATv2Conv(
            in_channels=hidden_channels * heads,
            out_channels=out_channels,
            heads=heads,
            dropout=dropout,
            edge_dim=1,
            concat=False,
        )

        self.norm1 = nn.LayerNorm(hidden_channels * heads)
        self.norm2 = nn.LayerNorm(out_channels)
        self.dropout = dropout

    def forward(self, x, edge_index, edge_attr, return_attention=False):
        """
        Parameters
        ----------
        x          : (num_nodes, in_channels)
        edge_index : (2, E)
        edge_attr  : (E,) or (E, 1) functional-connectivity weights

        Returns
        -------
        h_out : (num_nodes, out_channels)
        attn  : (only if return_attention) (edge_index, weights) of the final
                layer, including self-loops; weights shape (E + num_nodes, heads)
        """
        if edge_attr.dim() == 1:
            edge_attr = edge_attr.unsqueeze(-1)  # GATv2Conv expects (E, edge_dim)

        h = self.gat1(x, edge_index, edge_attr)
        h = self.norm1(h)
        h = F.elu(h)
        h = F.dropout(h, p=self.dropout, training=self.training)

        if return_attention:
            h_out, (attn_edge_index, attn_weights) = self.gat2(
                h, edge_index, edge_attr, return_attention_weights=True
            )
        else:
            h_out = self.gat2(h, edge_index, edge_attr)

        h_out = self.norm2(h_out)
        h_out = F.elu(h_out)

        if return_attention:
            return h_out, (attn_edge_index, attn_weights)
        return h_out
