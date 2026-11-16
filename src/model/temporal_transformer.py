"""
Stage 3: Temporal Transformer
------------------------------
Consumes the spatial encoder output (B, T', N, D) plus its (B, T') window
mask.

For every ROI independently, its sequence across the T' windows goes
through a Transformer encoder (multi-head self-attention + positional
encoding + residual connections). Weights are shared across ROIs and
subjects: (subject, ROI) pairs are folded into the batch dimension.
Padded windows are excluded through a key-padding mask and zeroed in the
output.

Output: (B, T', N, D), temporally contextualised. No pooling yet (Stage 4).
"""

import torch.nn as nn

from .positional_encoding import PositionalEncoding


class TemporalTransformer(nn.Module):

    def __init__(
        self,
        d_model: int = 32,       # must match the spatial encoder's out_channels
        nhead: int = 4,
        num_layers: int = 2,
        dim_feedforward: int = 128,
        dropout: float = 0.2,
        max_len: int = 500,
    ):
        super().__init__()
        self.d_model = d_model
        self.nhead = nhead
        self.pos_encoder = PositionalEncoding(d_model, max_len=max_len)

        encoder_layer = nn.TransformerEncoderLayer(
            d_model=d_model,
            nhead=nhead,
            dim_feedforward=dim_feedforward,
            dropout=dropout,
            batch_first=True,
            activation="gelu",
            norm_first=False,   # post-norm: LayerNorm(h + MHA(h)); manual path below relies on this
        )
        # Nested-tensor fast path disabled so train and eval take the same code path.
        self.transformer = nn.TransformerEncoder(
            encoder_layer, num_layers=num_layers, enable_nested_tensor=False)

    def forward(self, x, mask=None, return_attention=False):
        """
        Parameters
        ----------
        x    : (B, T', N, D)
        mask : (B, T') bool, True = real window; None = no padding

        Returns
        -------
        out  : (B, T', N, D), zeros at padded windows
        attn : (only if return_attention) list per layer of
               (B, N, nhead, T', T') attention weights
        """
        B, T, N, D = x.shape
        if D != self.d_model:
            raise ValueError(f"expected d_model={self.d_model}, got {D}")

        h = x.permute(0, 2, 1, 3).reshape(B * N, T, D)  # one sequence per (subject, ROI)
        h = self.pos_encoder(h)

        pad_mask = None
        if mask is not None and not bool(mask.all()):
            pad_mask = (~mask).unsqueeze(1).expand(B, N, T).reshape(B * N, T)

        attn_all = None
        if not return_attention:
            h = self.transformer(h, src_key_padding_mask=pad_mask)
        else:
            # Step through layers manually (same post-norm maths) to collect attention.
            attn_all = []
            for layer in self.transformer.layers:
                if layer.norm_first:
                    raise NotImplementedError("Attention extraction assumes post-norm layers")
                attn_out, attn_w = layer.self_attn(
                    h, h, h, key_padding_mask=pad_mask,
                    need_weights=True, average_attn_weights=False)
                attn_all.append(attn_w.reshape(B, N, self.nhead, T, T))
                h = layer.norm1(h + layer.dropout1(attn_out))
                ff = layer.linear2(layer.dropout(layer.activation(layer.linear1(h))))
                h = layer.norm2(h + layer.dropout2(ff))

        out = h.reshape(B, N, T, D).permute(0, 2, 1, 3)  # back to (B, T', N, D)
        if mask is not None:
            out = out * mask[:, :, None, None].to(out.dtype)
        return (out, attn_all) if return_attention else out
