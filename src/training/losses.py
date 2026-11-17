"""
Contrastive loss for graph contrastive learning (GCL)
------------------------------------------------------
Joint training objective:  L_total = L_CE + lambda * L_NT-Xent

NT-Xent (normalised temperature-scaled cross entropy, SimCLR) is the
standard symmetric form of InfoNCE: with two augmented views of B
subjects, each of the 2B embeddings has its other view as the positive
and the remaining 2B - 2 embeddings as negatives.
"""

import torch
import torch.nn.functional as F

from ..graph.augmentation import augment_graph_sequence


def nt_xent_loss(z1, z2, temperature: float = 0.5):
    """
    Parameters
    ----------
    z1, z2      : (B, P) projections of two views of the same B subjects
    temperature : tau

    Returns
    -------
    loss : scalar tensor
    """
    B = z1.size(0)
    if B < 2:
        raise ValueError("NT-Xent needs at least 2 subjects in the batch")
    z = F.normalize(torch.cat([z1, z2], dim=0), dim=-1)  # (2B, P)
    sim = (z @ z.t()) / temperature                       # (2B, 2B)
    self_mask = torch.eye(2 * B, dtype=torch.bool, device=z.device)
    sim = sim.masked_fill(self_mask, float("-inf"))       # exclude self-similarity
    targets = torch.cat([torch.arange(B, 2 * B), torch.arange(0, B)]).to(z.device)
    return F.cross_entropy(sim, targets)


def contrastive_loss(model, batch_graph_sequences, temperature: float = 0.5,
                     mask_prob: float = 0.2, edge_drop_prob: float = 0.2):
    """
    Two augmented views per subject -> model.encode -> model.project -> NT-Xent.

    Parameters
    ----------
    model                 : STGTModel (gradients flow through encode/project)
    batch_graph_sequences : list of graph sequences, one per subject (B >= 2)
    """
    view1 = [augment_graph_sequence(gs, mask_prob, edge_drop_prob) for gs in batch_graph_sequences]
    view2 = [augment_graph_sequence(gs, mask_prob, edge_drop_prob) for gs in batch_graph_sequences]
    z1 = model.project(model.encode(view1)[0])
    z2 = model.project(model.encode(view2)[0])
    return nt_xent_loss(z1, z2, temperature)
