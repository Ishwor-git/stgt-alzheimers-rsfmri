"""
train.py -- End-to-end training loop for the Spatiotemporal Graph
Transformer (STGT).

Ties together every stage built so far:
    Stage 1  dynamic_graph_construction.py  -> per-subject graph sequences
    Stage 2-4 stgt_model_with_gcl.py (STGTModel) -> forward pass / classifier
    Stage 5  stgt_model_with_gcl.py (GCL/InfoNCE) -> contrastive regularizer
    Stage 6  gbig_explainability.py            -> post-hoc explainability

This script provides:
    1. A minimal Dataset abstraction (`ADNISubjectDataset`) that currently
       generates synthetic subjects, but is structured so that swapping
       in real ADNI + Schaefer ROI time series only requires changing
       `_load_subject_roi_timeseries()`.
    2. A training loop that computes the joint objective
           L_total = L_CE + lambda * L_InfoNCE
       per Section 3.3.5, with train/validation split and the
       evaluation metrics listed in Section 3.5.1.
    3. Checkpointing of the best model (by validation accuracy).

NOTE ON REAL DATA: To connect this to real ADNI subjects, replace
`_load_subject_roi_timeseries()` so that it reads the actual N x T
ROI time-series matrix (produced by the Section 3.2 preprocessing
pipeline -- SPM12/DPARSF + Schaefer-200 parcellation) from disk
(e.g. a .npy or .csv per subject), and replace `_load_subject_label()`
to read the true CN/MCI/AD diagnosis from the ADNI clinical data
table instead of a random label.
"""

import random
from dataclasses import dataclass, field

import numpy as np
import torch
import torch.nn.functional as F
from sklearn.metrics import (
    accuracy_score, precision_recall_fscore_support, roc_auc_score,
    confusion_matrix,
)

from dynamic_graph_construction import build_dynamic_graph_sequence
from stgt_model_with_gcl import STGTModel, batch_info_nce_loss


# =======================================================================
# 1. Dataset abstraction
# =======================================================================
CLASS_NAMES = ["NC", "MCI", "AD"]


@dataclass
class TrainConfig:
    n_rois: int = 200          # Schaefer-200
    n_timepoints: int = 140    # typical rs-fMRI scan length
    window_size: int = 30
    stride: int = 5
    top_k_edges: int = 10

    d_model: int = 32
    gat_hidden: int = 64
    gat_heads: int = 4
    transformer_heads: int = 4
    transformer_layers: int = 2
    transformer_ff: int = 128
    classifier_hidden: int = 64

    lr: float = 1e-3
    weight_decay: float = 1e-4
    epochs: int = 5
    batch_size: int = 4          # subjects per batch (kept small: graph seqs are heavy)
    lambda_gcl: float = 0.5      # weight on L_InfoNCE (Section 3.3.5)
    gcl_temperature: float = 0.5
    mask_prob: float = 0.2
    edge_drop_prob: float = 0.2

    n_train_subjects: int = 24
    n_val_subjects: int = 8
    seed: int = 0


def _load_subject_roi_timeseries(subject_idx: int, cfg: TrainConfig) -> np.ndarray:
    """
    Placeholder data loader -- generates a synthetic N x T ROI time
    series per subject.

    >>> REPLACE THIS with real data loading, e.g.:
    >>> return np.load(f"/path/to/adni/roi_timeseries/subject_{subject_idx}.npy")
    """
    rng = np.random.RandomState(subject_idx)
    return rng.randn(cfg.n_rois, cfg.n_timepoints)


def _load_subject_label(subject_idx: int, cfg: TrainConfig) -> int:
    """
    Placeholder label loader -- assigns a pseudo-random but
    deterministic label per subject.

    >>> REPLACE THIS with the real ADNI clinical diagnosis lookup,
    >>> e.g. reading from the ADNIMERGE.csv clinical data table:
    >>> return diagnosis_map[subject_id]   # 0=NC, 1=MCI, 2=AD
    """
    rng = random.Random(subject_idx + 1000)
    return rng.choice([0, 1, 2])


class ADNISubjectDataset:
    """
    Wraps subject-level access: builds the Stage-1 dynamic graph
    sequence on demand and returns it alongside the ground-truth label.
    """

    def __init__(self, subject_indices, cfg: TrainConfig):
        self.subject_indices = subject_indices
        self.cfg = cfg

    def __len__(self):
        return len(self.subject_indices)

    def __getitem__(self, i):
        subj_idx = self.subject_indices[i]
        roi_ts = _load_subject_roi_timeseries(subj_idx, self.cfg)
        label = _load_subject_label(subj_idx, self.cfg)

        graph_sequence = build_dynamic_graph_sequence(
            roi_ts,
            window_size=self.cfg.window_size,
            stride=self.cfg.stride,
            top_k=self.cfg.top_k_edges,
        )
        return graph_sequence, label

    def iterate_batches(self, batch_size, shuffle=True):
        """Yields (list_of_graph_sequences, label_tensor) batches."""
        order = list(range(len(self)))
        if shuffle:
            random.shuffle(order)

        for start in range(0, len(order), batch_size):
            batch_idx = order[start:start + batch_size]
            if len(batch_idx) < 2:
                continue  # InfoNCE needs at least 2 subjects for negatives
            graph_seqs, labels = [], []
            for idx in batch_idx:
                gs, label = self[idx]
                graph_seqs.append(gs)
                labels.append(label)
            yield graph_seqs, torch.tensor(labels, dtype=torch.long)


# =======================================================================
# 2. Train / validate for one epoch
# =======================================================================
def run_epoch(model, dataset, cfg: TrainConfig, optimizer=None):
    """
    Runs one pass over `dataset`. If `optimizer` is provided, runs in
    training mode (backprop + step); otherwise runs in eval mode
    (no gradients, used for validation).

    Returns
    -------
    metrics : dict with loss components and classification metrics
              (Section 3.5.1: accuracy, precision, recall, F1, AUC-ROC).
    """
    is_train = optimizer is not None
    model.train() if is_train else model.eval()

    all_preds, all_labels, all_probs = [], [], []
    total_ce, total_gcl, total_loss, n_batches = 0.0, 0.0, 0.0, 0

    batch_iter = dataset.iterate_batches(cfg.batch_size, shuffle=is_train)

    for graph_seqs, labels in batch_iter:
        context = torch.enable_grad() if is_train else torch.no_grad()

        if is_train:
            probs_list = []
            for gs in graph_seqs:
                probs, z_G, w_w, r_w = model(gs)
                probs_list.append(probs)
            probs_batch = torch.stack(probs_list)  # (B, 3)
            ce_loss = F.cross_entropy(probs_batch, labels)

            gcl_loss = batch_info_nce_loss(
                model, graph_seqs,
                temperature=cfg.gcl_temperature,
                mask_prob=cfg.mask_prob,
                edge_drop_prob=cfg.edge_drop_prob,
            )
            loss = ce_loss + cfg.lambda_gcl * gcl_loss

            optimizer.zero_grad()
            loss.backward()
            optimizer.step()
        else:
            with torch.no_grad():
                probs_list = [model(gs)[0] for gs in graph_seqs]
                probs_batch = torch.stack(probs_list)
                ce_loss = F.cross_entropy(probs_batch, labels)
                gcl_loss = torch.tensor(0.0)  # skip GCL at eval time
                loss = ce_loss

        total_ce += ce_loss.item()
        total_gcl += gcl_loss.item()
        total_loss += loss.item()
        n_batches += 1

        preds = torch.argmax(probs_batch, dim=1)
        all_preds.extend(preds.tolist())
        all_labels.extend(labels.tolist())
        all_probs.extend(probs_batch.detach().numpy().tolist())

    n_batches = max(n_batches, 1)
    metrics = {
        "loss": total_loss / n_batches,
        "ce_loss": total_ce / n_batches,
        "gcl_loss": total_gcl / n_batches,
    }
    metrics.update(compute_classification_metrics(all_labels, all_preds, all_probs))
    return metrics


# =======================================================================
# 3. Evaluation metrics (Section 3.5.1)
# =======================================================================
def compute_classification_metrics(y_true, y_pred, y_probs):
    """
    Computes Accuracy, Precision, Recall, F1-Score, and (macro,
    one-vs-rest) AUC-ROC, plus the confusion matrix, as specified in
    Section 3.5.1.
    """
    if len(set(y_true)) < 2:
        # Can't compute AUC-ROC meaningfully with only one class present
        auc = float("nan")
    else:
        try:
            auc = roc_auc_score(
                y_true, y_probs, multi_class="ovr", labels=[0, 1, 2]
            )
        except ValueError:
            auc = float("nan")

    precision, recall, f1, _ = precision_recall_fscore_support(
        y_true, y_pred, labels=[0, 1, 2], average="macro", zero_division=0
    )
    acc = accuracy_score(y_true, y_pred)
    cm = confusion_matrix(y_true, y_pred, labels=[0, 1, 2]).tolist()

    return {
        "accuracy": acc,
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "auc_roc": auc,
        "confusion_matrix": cm,
    }


# =======================================================================
# 4. Main training entry point
# =======================================================================
def main(cfg: TrainConfig):
    torch.manual_seed(cfg.seed)
    np.random.seed(cfg.seed)
    random.seed(cfg.seed)

    train_ids = list(range(cfg.n_train_subjects))
    val_ids = list(range(cfg.n_train_subjects, cfg.n_train_subjects + cfg.n_val_subjects))

    train_set = ADNISubjectDataset(train_ids, cfg)
    val_set = ADNISubjectDataset(val_ids, cfg)

    model = STGTModel(
        window_size=cfg.window_size,
        gat_hidden=cfg.gat_hidden,
        d_model=cfg.d_model,
        gat_heads=cfg.gat_heads,
        transformer_heads=cfg.transformer_heads,
        transformer_layers=cfg.transformer_layers,
        transformer_ff=cfg.transformer_ff,
        classifier_hidden=cfg.classifier_hidden,
    )
    optimizer = torch.optim.Adam(
        model.parameters(), lr=cfg.lr, weight_decay=cfg.weight_decay
    )

    best_val_acc = -1.0
    best_state = None

    for epoch in range(1, cfg.epochs + 1):
        train_metrics = run_epoch(model, train_set, cfg, optimizer=optimizer)
        val_metrics = run_epoch(model, val_set, cfg, optimizer=None)

        print(f"\nEpoch {epoch}/{cfg.epochs}")
        print(
            f"  Train | loss={train_metrics['loss']:.4f} "
            f"(CE={train_metrics['ce_loss']:.4f}, GCL={train_metrics['gcl_loss']:.4f}) "
            f"acc={train_metrics['accuracy']:.3f} f1={train_metrics['f1']:.3f}"
        )
        print(
            f"  Val   | loss={val_metrics['loss']:.4f} "
            f"acc={val_metrics['accuracy']:.3f} f1={val_metrics['f1']:.3f} "
            f"auc={val_metrics['auc_roc']:.3f}"
        )

        if val_metrics["accuracy"] > best_val_acc:
            best_val_acc = val_metrics["accuracy"]
            best_state = {k: v.clone() for k, v in model.state_dict().items()}
            print(f"  -> New best validation accuracy: {best_val_acc:.3f} (checkpoint saved in-memory)")

    if best_state is not None:
        model.load_state_dict(best_state)
        torch.save(best_state, "stgt_best_model.pt")
        print(f"\nBest model (val_acc={best_val_acc:.3f}) saved to stgt_best_model.pt")

    return model, best_val_acc


if __name__ == "__main__":
    # Small / fast config so the self-test runs quickly on synthetic
    # data (reduced timepoints and subject count vs. real ADNI scale).
    # For real training, restore n_timepoints=140, window_size=30,
    # stride=5, and increase epochs / n_train_subjects / n_val_subjects
    # substantially (full ADNI-2 + ADNI-3 cohort sizes).
    cfg = TrainConfig(
        n_timepoints=100,
        window_size=20,
        stride=10,
        epochs=3,
        n_train_subjects=8,
        n_val_subjects=4,
        batch_size=4,
    )
    main(cfg)
