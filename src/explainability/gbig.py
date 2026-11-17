"""
Graph-Based Integrated Gradients (GB-IG)
-----------------------------------------
Integrated Gradients (Sundararajan et al., 2017) adapted to a SEQUENCE of
graphs: node features and edge weights of every window are interpolated
from a zero baseline ("no signal") to the real input while the topology
(edge_index) stays fixed, and gradients of the target-class probability
are integrated along that path.

Attributions are returned per window, per ROI (node) and per edge, both
signed (towards / away from the target class) and absolute. The
completeness gap |sum(IG) - (f(input) - f(baseline))| is returned as a
convergence / faithfulness sanity check.

Implementation notes
  * Midpoint Riemann sum: alpha_k = (k + 0.5) / steps.
  * `batch_steps` interpolation points run as one batch. Summing the target
    over the batch still yields per-sample gradients because samples never
    interact (disconnected graphs in the GAT, per-sequence transformer,
    per-sample pooling, dropout off in eval, equal lengths so no padding).
"""

import numpy as np
import torch
import torch.nn.functional as F
from torch_geometric.data import Data

from .gbig_result import GBIGResult


def make_baseline_sequence(graph_sequence):
    """Same topology, zero node features and edge weights ('no signal')."""
    return [
        Data(
            x=torch.zeros_like(s.x),
            edge_index=s.edge_index.clone(),
            edge_attr=torch.zeros_like(s.edge_attr),
        )
        for s in graph_sequence
    ]


def _target_probability(model, sequences, target_class):
    logits = model(sequences)[0]                       # (B, C)
    return F.softmax(logits, dim=-1)[:, target_class]  # (B,)


def graph_integrated_gradients(model, graph_sequence, target_class=None,
                               steps: int = 32, batch_steps: int = 8):
    """
    Parameters
    ----------
    model          : trained STGTModel
    graph_sequence : list[Data], one subject's graph sequence
    target_class   : class index to explain (0=NC, 1=MCI, 2=AD);
                     None = the model's predicted class
    steps          : number of interpolation points
    batch_steps    : interpolation points evaluated per forward pass

    Returns
    -------
    GBIGResult
    """
    model.eval()
    device = next(model.parameters()).device
    seq = [
        Data(x=s.x.to(device), edge_index=s.edge_index.to(device),
             edge_attr=s.edge_attr.to(device))
        for s in graph_sequence
    ]
    base = make_baseline_sequence(seq)
    T, N = len(seq), seq[0].num_nodes

    with torch.no_grad():
        probs = F.softmax(model(seq)[0], dim=-1)[0]
        if target_class is None:
            target_class = int(probs.argmax())
        f_input = float(probs[target_class])
        f_baseline = float(_target_probability(model, base, target_class)[0])

    node_grad = [torch.zeros_like(s.x) for s in seq]
    edge_grad = [torch.zeros_like(s.edge_attr) for s in seq]
    alphas = [(k + 0.5) / steps for k in range(steps)]

    for start in range(0, steps, batch_steps):
        batch, xs, eas = [], [], []
        for a in alphas[start:start + batch_steps]:
            interp = []
            for s, b in zip(seq, base):
                x = (b.x + a * (s.x - b.x)).requires_grad_(True)
                ea = (b.edge_attr + a * (s.edge_attr - b.edge_attr)).requires_grad_(True)
                interp.append(Data(x=x, edge_index=s.edge_index, edge_attr=ea))
                xs.append(x)
                eas.append(ea)
            batch.append(interp)
        target = _target_probability(model, batch, target_class).sum()
        grads = torch.autograd.grad(target, xs + eas)
        for i, g in enumerate(grads[:len(xs)]):
            node_grad[i % T] += g
        for i, g in enumerate(grads[len(xs):]):
            edge_grad[i % T] += g

    node_ig, node_importance = np.zeros((T, N)), np.zeros((T, N))
    edge_ig, edge_importance = [], []
    for t in range(T):
        ig_x = node_grad[t] / steps * (seq[t].x - base[t].x)  # (N, window)
        node_ig[t] = ig_x.sum(dim=1).cpu().numpy()
        node_importance[t] = ig_x.abs().sum(dim=1).cpu().numpy()
        ig_e = edge_grad[t] / steps * (seq[t].edge_attr - base[t].edge_attr)
        edge_ig.append(ig_e.cpu().numpy())
        edge_importance.append(ig_e.abs().cpu().numpy())

    attribution_sum = float(node_ig.sum() + sum(e.sum() for e in edge_ig))
    return GBIGResult(
        target_class=target_class,
        node_ig=node_ig,
        node_importance=node_importance,
        edge_ig=edge_ig,
        edge_importance=edge_importance,
        f_input=f_input,
        f_baseline=f_baseline,
        attribution_sum=attribution_sum,
        probabilities=probs.cpu().numpy(),
    )
