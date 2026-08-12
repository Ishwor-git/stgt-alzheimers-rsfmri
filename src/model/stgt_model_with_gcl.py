"""
Unified STGT Model + Stage 5: Graph Contrastive Learning (GCL)
-----------------------------------------------------------------
Part A: Wraps Stages 2-4 (Spatial GAT -> Temporal Transformer ->
Delayed Pooling -> Classifier) into a single end-to-end model,
`STGTModel`, so a subject's graph_sequence (Stage 1 output) can be
run through one call: probs, z_G, interpretability = model(graph_sequence)

Part B: Implements the self-supervised Graph Contrastive Learning
regularizer (Section 3.3.5). During training, each subject's dynamic
graph sequence is stochastically augmented twice (node feature
masking + edge perturbation), producing a positive pair (z_i, z_i+).
Other subjects in the batch serve as negatives. The InfoNCE loss
pulls positive pairs together and pushes negatives apart, improving
generalization on ADNI's small labeled sample size.

Total training objective (Section 3.3.5):
    L_total = L_CE + lambda * L_InfoNCE
"""

import copy
import random

import torch
import torch.nn as nn
import torch.nn.functional as F
from torch_geometric.data import Data

from dynamic_graph_construction import build_dynamic_graph_sequence
from spatial_gat import SpatialEncoderSequence
from temporal_transformer import TemporalTransformer
from pooling_classifier import DelayedGlobalPooling, ClassificationHead


# =======================================================================
# PART A -- Unified end-to-end model (Stages 2-4)
# =======================================================================
class STGTModel(nn.Module):
    """
    Spatiotemporal Graph Transformer: full model combining
        Stage 2 (Spatial GAT)
        Stage 3 (Temporal Transformer)
        Stage 4 (Delayed Global Pooling + Classification Head)

    Stage 1 (dynamic graph construction) stays outside this module
    since it's a fixed data-preparation step, not a learnable layer.
    """

    CLASS_NAMES = ["NC", "MCI", "AD"]

    def __init__(
        self,
        window_size: int,          # in_channels for GAT = raw BOLD segment length
        gat_hidden: int = 64,
        d_model: int = 32,         # GAT out_channels == Transformer d_model
        gat_heads: int = 4,
        transformer_heads: int = 4,
        transformer_layers: int = 2,
        transformer_ff: int = 128,
        classifier_hidden: int = 64,
        dropout: float = 0.2,
    ):
        super().__init__()

        self.spatial_encoder = SpatialEncoderSequence(
            in_channels=window_size,
            hidden_channels=gat_hidden,
            out_channels=d_model,
            heads=gat_heads,
        )
        self.temporal_encoder = TemporalTransformer(
            d_model=d_model,
            nhead=transformer_heads,
            num_layers=transformer_layers,
            dim_feedforward=transformer_ff,
            dropout=dropout,
        )
        self.pooling = DelayedGlobalPooling(d_model)
        self.classifier = ClassificationHead(d_model, classifier_hidden, num_classes=3)

        self.d_model = d_model

    def encode(self, graph_sequence):
        """
        Runs Stages 2-3-pooling only, returning the graph-level
        embedding z_G. Used both for classification (below) and for
        the contrastive loss (Part B), since GCL operates on the same
        encoder before the classification head.
        """
        spatial_emb = self.spatial_encoder(graph_sequence)      # (T', N, D)
        temporal_emb = self.temporal_encoder(spatial_emb)       # (T', N, D)
        z_G, window_weights, roi_weights = self.pooling(temporal_emb)
        return z_G, window_weights, roi_weights

    def forward(self, graph_sequence):
        """
        Full forward pass: graph_sequence -> class probabilities.

        Returns
        -------
        probs           : (3,)     softmax [NC, MCI, AD]
        z_G             : (D,)     graph-level embedding
        window_weights  : (N, T')  interpretability signal
        roi_weights     : (N,)     interpretability signal
        """
        z_G, window_weights, roi_weights = self.encode(graph_sequence)
        logits = self.classifier(z_G)
        probs = F.softmax(logits, dim=-1)
        return probs, z_G, window_weights, roi_weights

    def predict(self, graph_sequence):
        probs, *_ = self.forward(graph_sequence)
        pred_idx = torch.argmax(probs).item()
        return {
            "prediction": self.CLASS_NAMES[pred_idx],
            "confidence": {
                name: round(probs[i].item(), 4)
                for i, name in enumerate(self.CLASS_NAMES)
            },
        }


# =======================================================================
# PART B -- Stage 5: Graph Contrastive Learning (GCL) with InfoNCE
# =======================================================================
def augment_graph_sequence(
    graph_sequence,
    mask_prob: float = 0.2,
    edge_drop_prob: float = 0.2,
):
    """
    Produces a stochastically augmented COPY of a subject's dynamic
    graph sequence, used to generate one "view" for contrastive
    learning (Section 3.3.5). Two independent calls to this function
    on the same subject produce the positive pair (z_i, z_i+).

    Augmentations applied independently to every window's snapshot:
      1. Node attribute masking -- randomly zero out a fraction of
         each ROI's BOLD feature vector, forcing the model to not
         rely on any single time point within the window.
      2. Edge perturbation (dropping) -- randomly remove a fraction
         of edges, forcing the model to not over-rely on any single
         functional connection.

    Parameters
    ----------
    graph_sequence : list[torch_geometric.data.Data]
    mask_prob      : fraction of node-feature entries to zero out
    edge_drop_prob : fraction of edges to randomly drop

    Returns
    -------
    augmented_sequence : list[torch_geometric.data.Data]  (new copies)
    """
    augmented_sequence = []
    for snapshot in graph_sequence:
        x = snapshot.x.clone()
        edge_index = snapshot.edge_index.clone()
        edge_attr = snapshot.edge_attr.clone()

        # --- 1. Node attribute masking ---
        mask = (torch.rand_like(x) > mask_prob).float()
        x = x * mask

        # --- 2. Edge perturbation (random edge dropping) ---
        num_edges = edge_index.size(1)
        keep_mask = torch.rand(num_edges) > edge_drop_prob
        edge_index = edge_index[:, keep_mask]
        edge_attr = edge_attr[keep_mask]

        augmented_sequence.append(
            Data(x=x, edge_index=edge_index, edge_attr=edge_attr)
        )
    return augmented_sequence


def info_nce_loss(z_anchor: torch.Tensor, z_positive: torch.Tensor,
                   z_negatives: torch.Tensor, temperature: float = 0.5):
    """
    Computes the InfoNCE loss for ONE anchor against its positive pair
    and a set of negatives from other subjects in the batch, matching
    the formula in Section 3.3.5:

        L = -log( exp(sim(z_i, z_i+)/tau) / sum_j exp(sim(z_i, z_j)/tau) )

    Parameters
    ----------
    z_anchor    : (D,)     embedding of the anchor's first augmented view
    z_positive  : (D,)     embedding of the anchor's second augmented view
    z_negatives : (M, D)   embeddings of M other subjects in the batch
    temperature : tau, the temperature hyperparameter

    Returns
    -------
    loss : scalar torch.Tensor
    """
    z_anchor = F.normalize(z_anchor, dim=-1)
    z_positive = F.normalize(z_positive, dim=-1)
    z_negatives = F.normalize(z_negatives, dim=-1)

    sim_pos = torch.dot(z_anchor, z_positive) / temperature           # scalar
    sim_negs = (z_negatives @ z_anchor) / temperature                 # (M,)

    logits = torch.cat([sim_pos.unsqueeze(0), sim_negs])              # (1+M,)
    labels = torch.zeros(1, dtype=torch.long)                         # positive is index 0

    loss = F.cross_entropy(logits.unsqueeze(0), labels)
    return loss


def batch_info_nce_loss(model: STGTModel, batch_graph_sequences, temperature: float = 0.5,
                         mask_prob: float = 0.2, edge_drop_prob: float = 0.2):
    """
    Computes the average InfoNCE loss across a batch of subjects.
    For each subject i in the batch:
        - generate two augmented views -> z_i, z_i+  (positive pair)
        - treat all OTHER subjects' (first-view) embeddings in the
          batch as negatives z_j

    Parameters
    ----------
    model                  : STGTModel (uses model.encode(), gradients flow through it)
    batch_graph_sequences  : list of graph_sequence, one per subject in the batch
    temperature, mask_prob, edge_drop_prob : augmentation / InfoNCE hyperparameters

    Returns
    -------
    avg_loss : scalar torch.Tensor, the batch-averaged L_InfoNCE
    """
    batch_size = len(batch_graph_sequences)
    assert batch_size >= 2, "Need at least 2 subjects in the batch for negatives"

    z_view1, z_view2 = [], []
    for graph_sequence in batch_graph_sequences:
        aug1 = augment_graph_sequence(graph_sequence, mask_prob, edge_drop_prob)
        aug2 = augment_graph_sequence(graph_sequence, mask_prob, edge_drop_prob)

        z1, _, _ = model.encode(aug1)
        z2, _, _ = model.encode(aug2)
        z_view1.append(z1)
        z_view2.append(z2)

    z_view1 = torch.stack(z_view1)  # (B, D)
    z_view2 = torch.stack(z_view2)  # (B, D)

    losses = []
    for i in range(batch_size):
        neg_indices = [j for j in range(batch_size) if j != i]
        z_negatives = z_view1[neg_indices]  # (B-1, D) -- other subjects' anchor views
        loss_i = info_nce_loss(z_view1[i], z_view2[i], z_negatives, temperature)
        losses.append(loss_i)

    return torch.stack(losses).mean()


# =======================================================================
# Self-test: build a mini "batch" of synthetic subjects, run classification
# loss + contrastive loss, and combine into L_total (Section 3.3.5)
# =======================================================================
if __name__ == "__main__":
    import numpy as np

    torch.manual_seed(0)
    np.random.seed(0)
    random.seed(0)

    N_ROIS = 200
    T_TIMEPOINTS = 140
    WINDOW_SIZE = 30
    STRIDE = 5
    D_MODEL = 32
    BATCH_SIZE = 4          # small synthetic batch of subjects
    LAMBDA_GCL = 0.5        # weight for L_InfoNCE in the joint objective

    model = STGTModel(window_size=WINDOW_SIZE, d_model=D_MODEL)
    optimizer = torch.optim.Adam(model.parameters(), lr=1e-3)

    # --- Build a synthetic batch: each subject has its own ROI time series
    # and a ground-truth label (0=NC, 1=MCI, 2=AD) ---
    batch_graph_sequences = []
    batch_labels = []
    for subj in range(BATCH_SIZE):
        roi_ts = np.random.randn(N_ROIS, T_TIMEPOINTS)
        gs = build_dynamic_graph_sequence(roi_ts, WINDOW_SIZE, STRIDE, top_k=10)
        batch_graph_sequences.append(gs)
        batch_labels.append(random.choice([0, 1, 2]))

    batch_labels = torch.tensor(batch_labels, dtype=torch.long)

    # --- Forward pass: classification loss (L_CE) ---
    all_probs = []
    for gs in batch_graph_sequences:
        probs, z_G, window_w, roi_w = model(gs)
        all_probs.append(probs)
    all_probs = torch.stack(all_probs)  # (B, 3)

    ce_loss = F.cross_entropy(all_probs, batch_labels)

    # --- Contrastive loss (L_InfoNCE) ---
    gcl_loss = batch_info_nce_loss(model, batch_graph_sequences, temperature=0.5)

    # --- Joint objective: L_total = L_CE + lambda * L_InfoNCE ---
    total_loss = ce_loss + LAMBDA_GCL * gcl_loss

    print(f"Batch size: {BATCH_SIZE}")
    print(f"Classification loss (L_CE):     {ce_loss.item():.4f}")
    print(f"Contrastive loss (L_InfoNCE):    {gcl_loss.item():.4f}")
    print(f"Joint loss (L_total, lambda={LAMBDA_GCL}): {total_loss.item():.4f}")

    # --- Confirm gradients flow through the whole model ---
    optimizer.zero_grad()
    total_loss.backward()
    optimizer.step()
    print("\nBackward pass + optimizer step completed successfully -- OK")

    print("\n--- Sample prediction after one training step ---")
    print(model.predict(batch_graph_sequences[0]))
