"""
Stage 3: Temporal Transformer
------------------------------
Consumes the output of Stage 2 (spatial_gat.py): a tensor of shape
(T', N, D) -- T' time windows, N ROIs, D-dim spatial embedding per ROI
per window.

For EVERY ROI independently, its own sequence across the T' windows
is treated as a temporal sequence and passed through a Transformer
encoder (multi-head self-attention + positional encoding + residual
connections, Section 3.3.3). The same Transformer weights are shared
across all 200 ROIs -- so the model learns one generalized "how does
connectivity evolve over time" pattern, applied per-region.

Output of this stage: (T', N, D) again (same shape), now temporally
contextualized -- each ROI's embedding at window t is informed by
that ROI's embeddings at ALL other windows. No pooling has happened
yet (delayed to Stage 4), so per-region and per-window identity is
still fully preserved.
"""

import math
import torch
import torch.nn as nn

from dynamic_graph_construction import build_dynamic_graph_sequence
from spatial_gat import SpatialEncoderSequence


# ---------------------------------------------------------------------
# 1. Sinusoidal positional encoding (standard Transformer PE)
# ---------------------------------------------------------------------
class PositionalEncoding(nn.Module):
    """
    Injects information about window order into the sequence, since
    self-attention itself has no notion of temporal order. Uses the
    standard sinusoidal encoding from Vaswani et al.
    """

    def __init__(self, d_model: int, max_len: int = 500):
        super().__init__()
        pe = torch.zeros(max_len, d_model)
        position = torch.arange(0, max_len, dtype=torch.float32).unsqueeze(1)
        div_term = torch.exp(
            torch.arange(0, d_model, 2, dtype=torch.float32)
            * (-math.log(10000.0) / d_model)
        )
        pe[:, 0::2] = torch.sin(position * div_term)
        pe[:, 1::2] = torch.cos(position * div_term)
        self.register_buffer("pe", pe.unsqueeze(0))  # (1, max_len, d_model)

    def forward(self, x):
        """x: (batch, T', d_model)"""
        return x + self.pe[:, : x.size(1), :]


# ---------------------------------------------------------------------
# 2. Temporal Transformer encoder (shared across all ROIs)
# ---------------------------------------------------------------------
class TemporalTransformer(nn.Module):
    """
    Standard Transformer encoder applied along the time-window axis.
    Same module/weights are reused for every ROI's sequence -- ROIs
    are folded into the batch dimension so this is done in one pass.
    """

    def __init__(
        self,
        d_model: int = 32,       # must match Stage 2's out_channels
        nhead: int = 4,
        num_layers: int = 2,
        dim_feedforward: int = 128,
        dropout: float = 0.2,
        max_len: int = 500,
    ):
        super().__init__()
        self.d_model = d_model
        self.pos_encoder = PositionalEncoding(d_model, max_len=max_len)

        encoder_layer = nn.TransformerEncoderLayer(
            d_model=d_model,
            nhead=nhead,
            dim_feedforward=dim_feedforward,
            dropout=dropout,
            batch_first=True,   # inputs shaped (batch, seq_len, d_model)
            activation="gelu",
            norm_first=False,   # post-norm, matches LayerNorm(h + MHA(h)) in proposal
        )
        self.transformer = nn.TransformerEncoder(encoder_layer, num_layers=num_layers)

    def forward(self, x, return_attention=False):
        """
        Parameters
        ----------
        x : torch.Tensor, shape (T', N, D)
            Output of Stage 2 for one subject: T' windows, N ROIs,
            D-dim spatial embedding per ROI.

        Returns
        -------
        out : torch.Tensor, shape (T', N, D)
            Temporally contextualized embeddings, same shape as input.
        attn_weights : list of (N, nhead, T', T') tensors per layer,
            only returned if return_attention=True -- this is what
            feeds the Temporal Attention Output (Section 4.3.2).
        """
        T_prime, N, D = x.shape
        assert D == self.d_model, f"expected d_model={self.d_model}, got {D}"

        # Fold ROIs into the batch dimension: (T', N, D) -> (N, T', D)
        # so each ROI is treated as an independent sequence of length T'.
        x = x.permute(1, 0, 2)  # (N, T', D)
        x = self.pos_encoder(x)

        if not return_attention:
            out = self.transformer(x)  # (N, T', D)
            out = out.permute(1, 0, 2)  # back to (T', N, D)
            return out

        # Manually step through layers to also collect attention weights
        attn_weights_all_layers = []
        h = x
        for layer in self.transformer.layers:
            # self_attn returns (attn_output, attn_output_weights)
            attn_out, attn_w = layer.self_attn(
                h, h, h, need_weights=True, average_attn_weights=False
            )
            attn_weights_all_layers.append(attn_w)  # (N, nhead, T', T')

            h = layer.norm1(h + layer.dropout1(attn_out))
            ff = layer.linear2(layer.dropout(layer.activation(layer.linear1(h))))
            h = layer.norm2(h + layer.dropout2(ff))

        out = h.permute(1, 0, 2)  # (T', N, D)
        return out, attn_weights_all_layers


# ---------------------------------------------------------------------
# 3. Self-test: chain Stage 1 -> Stage 2 -> Stage 3
# ---------------------------------------------------------------------
if __name__ == "__main__":
    import numpy as np

    torch.manual_seed(0)
    np.random.seed(0)

    N_ROIS = 200
    T_TIMEPOINTS = 140
    WINDOW_SIZE = 30
    STRIDE = 5
    D_MODEL = 32   # must match Stage 2 out_channels

    # --- Stage 1 ---
    synthetic_roi_ts = np.random.randn(N_ROIS, T_TIMEPOINTS)
    graph_sequence = build_dynamic_graph_sequence(
        synthetic_roi_ts, window_size=WINDOW_SIZE, stride=STRIDE, top_k=10,
    )
    print(f"Stage 1 output: {len(graph_sequence)} snapshots")

    # --- Stage 2 ---
    spatial_encoder = SpatialEncoderSequence(
        in_channels=WINDOW_SIZE, hidden_channels=64, out_channels=D_MODEL, heads=4,
    )
    spatial_embeddings = spatial_encoder(graph_sequence)  # (T', N, D_MODEL)
    print(f"Stage 2 output shape: {spatial_embeddings.shape}")

    # --- Stage 3 ---
    temporal_transformer = TemporalTransformer(
        d_model=D_MODEL, nhead=4, num_layers=2, dim_feedforward=128,
    )
    temporal_embeddings, attn_weights = temporal_transformer(
        spatial_embeddings, return_attention=True
    )

    print(f"\nStage 3 output shape (T', N, D): {temporal_embeddings.shape}")
    print(f"Number of Transformer layers with collected attention: {len(attn_weights)}")
    print(f"Attention shape per layer (N, nhead, T', T'): {attn_weights[0].shape}")

    # Sanity check: shape is preserved (no pooling yet)
    assert temporal_embeddings.shape == spatial_embeddings.shape
    print("\nShape preserved end-to-end through Stage 3 (no pooling yet) -- OK")
