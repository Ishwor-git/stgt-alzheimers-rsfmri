"""
Stage 2: Spatial Graph Attention Network (GAT)
-----------------------------------------------
Consumes the graph_sequence produced by Stage 1
(dynamic_graph_construction.py) -- a list of T' graph snapshots,
each with 200 ROI nodes and sparse functional-connectivity edges.

The SAME GAT (shared weights) is applied independently to every
snapshot Gt. This learns a generalized spatial attention pattern
across the brain rather than overfitting to any single window.

Output of this stage: a tensor of shape (T', N, D_out) -- one
D_out-dimensional embedding per ROI, per time window. No pooling
happens here (per architecture: pooling is delayed to Stage 4).
This feeds directly into Stage 3 (Temporal Transformer).
"""

import torch
import torch.nn as nn
import torch.nn.functional as F
from torch_geometric.nn import GATv2Conv
from torch_geometric.data import Data, Batch

from dynamic_graph_construction import build_dynamic_graph_sequence


# ---------------------------------------------------------------------
# 1. Spatial GAT encoder (applied to a single graph snapshot)
# ---------------------------------------------------------------------
class SpatialGAT(nn.Module):
    """
    Two-layer Graph Attention Network that encodes one graph snapshot
    Gt into ROI-level embeddings, using learned attention over edges
    (Section 3.3.2 of the proposal).

    Uses GATv2Conv (an improved, more expressive attention scoring
    function than the original GAT) with multi-head attention.
    """

    def __init__(
        self,
        in_channels: int,      # window_size (raw BOLD features per ROI)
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
            edge_dim=1,          # use functional-connectivity weight as edge feature
            concat=True,
        )

        # Layer 2: final head, averaged (concat=False) -> clean out_channels embedding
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
        x          : (N, in_channels)   node features for one snapshot
        edge_index : (2, E)             graph connectivity
        edge_attr  : (E,)               functional connectivity weights

        Returns
        -------
        h_out : (N, out_channels)  ROI embeddings for this snapshot
        attn  : attention weights from the final layer (if requested) --
                used later for clinical interpretability (Section 3.3.4)
        """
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
            attn_edge_index, attn_weights = None, None

        h_out = self.norm2(h_out)
        h_out = F.elu(h_out)

        if return_attention:
            return h_out, (attn_edge_index, attn_weights)
        return h_out


# ---------------------------------------------------------------------
# 2. Apply the shared GAT across an entire graph SEQUENCE
# ---------------------------------------------------------------------
class SpatialEncoderSequence(nn.Module):
    """
    Wraps SpatialGAT so it can be applied to a full sequence of T'
    graph snapshots for one subject, using a single shared set of
    weights (this is what makes the spatial pattern generalize across
    time rather than being re-learned per window).
    """

    def __init__(self, in_channels, hidden_channels=64, out_channels=32, heads=4):
        super().__init__()
        self.gat = SpatialGAT(in_channels, hidden_channels, out_channels, heads)
        self.out_channels = out_channels

    def forward(self, graph_sequence, return_attention=False):
        """
        Parameters
        ----------
        graph_sequence : list[torch_geometric.data.Data], length T'
            Output of Stage 1 for one subject.

        Returns
        -------
        embeddings : torch.Tensor, shape (T', N, out_channels)
            Spatially-encoded ROI embeddings for every window.
        attentions : list of per-window attention weights (only if
            return_attention=True) -- used for the Connectivity
            Heatmap / spatial interpretability output (Section 3.3.4).
        """
        embeddings = []
        attentions = []

        for snapshot in graph_sequence:
            if return_attention:
                h, attn = self.gat(
                    snapshot.x, snapshot.edge_index, snapshot.edge_attr,
                    return_attention=True,
                )
                attentions.append(attn)
            else:
                h = self.gat(snapshot.x, snapshot.edge_index, snapshot.edge_attr)

            embeddings.append(h)  # (N, out_channels)

        # Stack into (T', N, out_channels)
        embeddings = torch.stack(embeddings, dim=0)

        if return_attention:
            return embeddings, attentions
        return embeddings


# ---------------------------------------------------------------------
# 3. Self-test: chain Stage 1 -> Stage 2
# ---------------------------------------------------------------------
if __name__ == "__main__":
    import numpy as np

    torch.manual_seed(0)
    np.random.seed(0)

    N_ROIS = 200
    T_TIMEPOINTS = 140
    WINDOW_SIZE = 30
    STRIDE = 5

    # --- Stage 1 output (replace with real preprocessed ROI time series) ---
    synthetic_roi_ts = np.random.randn(N_ROIS, T_TIMEPOINTS)
    graph_sequence = build_dynamic_graph_sequence(
        synthetic_roi_ts, window_size=WINDOW_SIZE, stride=STRIDE, top_k=10,
    )
    print(f"Stage 1 output: {len(graph_sequence)} graph snapshots, "
          f"each x shape {graph_sequence[0].x.shape}")

    # --- Stage 2: Spatial GAT applied across the sequence ---
    spatial_encoder = SpatialEncoderSequence(
        in_channels=WINDOW_SIZE,   # node feature dim = window_size
        hidden_channels=64,
        out_channels=32,
        heads=4,
    )

    embeddings, attentions = spatial_encoder(graph_sequence, return_attention=True)

    print(f"\nStage 2 output shape (T', N, out_channels): {embeddings.shape}")
    print(f"Number of attention snapshots collected: {len(attentions)}")

    edge_index_attn, attn_weights = attentions[0]
    print(f"First-window attention: edge_index {edge_index_attn.shape}, "
          f"weights {attn_weights.shape}")
