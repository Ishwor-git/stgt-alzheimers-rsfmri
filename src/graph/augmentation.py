"""
Graph augmentations for contrastive learning
---------------------------------------------
Produces a stochastically augmented COPY of a subject's graph sequence.
Two independent calls on the same subject give a positive pair for the
NT-Xent loss (src/training/losses.py).

Applied independently to every window:
  1. Node attribute masking -- zero a random fraction of the entries of x,
     so the model cannot rely on any single time point.
  2. Edge dropping -- remove a random fraction of UNDIRECTED edges (both
     directions of a pair are kept or dropped together, preserving the
     symmetric graphs built in graph_computation.py).
"""

import torch
from torch_geometric.data import Data


def augment_graph_sequence(graph_sequence, mask_prob: float = 0.2,
                           edge_drop_prob: float = 0.2):
    """
    Parameters
    ----------
    graph_sequence : list[Data]
    mask_prob      : fraction of node-feature entries zeroed
    edge_drop_prob : fraction of undirected edges dropped

    Returns
    -------
    augmented : list[Data] (new objects; the input is not modified)
    """
    augmented = []
    for snap in graph_sequence:
        x = snap.x * (torch.rand_like(snap.x) >= mask_prob).to(snap.x.dtype)

        edge_index, edge_attr = snap.edge_index, snap.edge_attr
        if edge_drop_prob > 0 and edge_index.size(1) > 0:
            lo = torch.minimum(edge_index[0], edge_index[1])
            hi = torch.maximum(edge_index[0], edge_index[1])
            pair_key = lo * snap.num_nodes + hi  # same key for i->j and j->i
            uniq, inverse = torch.unique(pair_key, return_inverse=True)
            keep_pair = torch.rand(uniq.numel(), device=edge_index.device) >= edge_drop_prob
            keep = keep_pair[inverse]
            edge_index, edge_attr = edge_index[:, keep], edge_attr[keep]

        augmented.append(Data(x=x, edge_index=edge_index, edge_attr=edge_attr))
    return augmented
