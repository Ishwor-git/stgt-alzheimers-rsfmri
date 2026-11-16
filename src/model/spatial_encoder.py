"""
Stage 2b: Spatial encoder over graph sequences
-----------------------------------------------
Applies the shared SpatialGAT to every window of every subject in a batch
in ONE call: all snapshots are merged into a single disconnected PyG
`Batch`, which is mathematically identical to looping over windows.

Subjects may have different numbers of windows T' (scan durations differ
across ADNI phases), so outputs are padded to the batch's longest T' and
returned with a boolean mask (True = real window, False = padding).
Downstream stages (temporal transformer, pooling) must respect the mask.
"""

import torch
import torch.nn as nn
from torch.nn.utils.rnn import pad_sequence
from torch_geometric.data import Batch, Data

from .spatial_gat import SpatialGAT


def as_batch(graph_sequences):
    """Accepts one sequence (list[Data]) or a batch (list[list[Data]])."""
    if len(graph_sequences) == 0:
        raise ValueError("Empty input")
    if isinstance(graph_sequences[0], Data):
        return [graph_sequences]
    return list(graph_sequences)


class SpatialEncoderSequence(nn.Module):

    def __init__(self, in_channels, hidden_channels=64, out_channels=32,
                 heads=4, dropout=0.2):
        super().__init__()
        self.gat = SpatialGAT(in_channels, hidden_channels, out_channels, heads, dropout)
        self.out_channels = out_channels

    def forward(self, graph_sequences, return_attention=False):
        """
        Parameters
        ----------
        graph_sequences : list[Data] (one subject) or list[list[Data]] (batch)

        Returns
        -------
        embeddings : (B, T'_max, N, out_channels), zeros at padded windows
        mask       : (B, T'_max) bool, True for real windows
        attentions : (only if return_attention) list over subjects of lists
                     over windows of (edge_index, weights) -- final-layer
                     attention with window-local node indices, including
                     the self-loops GATv2Conv adds.
        """
        batch_seqs = as_batch(graph_sequences)
        lengths = [len(seq) for seq in batch_seqs]
        if min(lengths) == 0:
            raise ValueError("Every subject needs at least one window")

        flat = [snap for seq in batch_seqs for snap in seq]
        num_nodes = flat[0].num_nodes
        if any(s.num_nodes != num_nodes for s in flat):
            raise ValueError("All snapshots must have the same number of ROIs")

        batch = Batch.from_data_list(flat)  # one big disconnected graph
        out = self.gat(batch.x, batch.edge_index, batch.edge_attr,
                       return_attention=return_attention)
        h, attn = out if return_attention else (out, None)

        h = h.view(len(flat), num_nodes, -1)  # (total_windows, N, D)
        embeddings = pad_sequence(torch.split(h, lengths), batch_first=True)  # (B, T'max, N, D)
        mask = torch.zeros(len(lengths), max(lengths), dtype=torch.bool, device=h.device)
        for b, L in enumerate(lengths):
            mask[b, :L] = True

        if not return_attention:
            return embeddings, mask

        # Split the batched attention back into per-subject, per-window pieces
        attn_edge_index, attn_weights = attn
        edge_graph = batch.batch[attn_edge_index[1]]  # window each edge belongs to
        per_window = []
        for g in range(len(flat)):
            sel = edge_graph == g
            per_window.append((attn_edge_index[:, sel] - batch.ptr[g], attn_weights[sel]))
        attentions, offset = [], 0
        for L in lengths:
            attentions.append(per_window[offset:offset + L])
            offset += L
        return embeddings, mask, attentions
