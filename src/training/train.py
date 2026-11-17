"""
Training loop
--------------
    L_total = L_CE (class-weighted, on logits) + lambda * L_NT-Xent

Participant-level train/val/test split (saved and reused), best epoch
selected by validation macro-F1, best checkpoint evaluated once on test.

Run from the repo root:  python -m src.training.train
"""

import random
from dataclasses import asdict
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F
from torch_geometric.data import Data

from stgt_common.constants.classes import NUM_CLASSES

from ..evaluation.metrics import compute_classification_metrics
from ..graph.timeseries import window_params
from ..model.stgt_model import STGTModel
from .config import TrainConfig
from .data_sources import load_manifest, synthetic_records
from .dataset import ADNISubjectDataset
from .losses import contrastive_loss
from .split import load_or_create_split, records_for


def resolve_device(name: str) -> torch.device:
    if name == "auto":
        return torch.device("cuda" if torch.cuda.is_available() else "cpu")
    return torch.device(name)


def _to_device(graph_sequence, device):
    """Device copies; PyG's Data.to() is in-place and would move the cache."""
    return [
        Data(x=s.x.to(device), edge_index=s.edge_index.to(device),
             edge_attr=s.edge_attr.to(device))
        for s in graph_sequence
    ]


def class_weights(records, device) -> torch.Tensor:
    """Inverse-frequency weights total / (C * count); 0 for classes absent from training."""
    counts = np.bincount([r.label for r in records], minlength=NUM_CLASSES).astype(float)
    weights = np.where(counts > 0, counts.sum() / (NUM_CLASSES * np.maximum(counts, 1)), 0.0)
    return torch.tensor(weights, dtype=torch.float32, device=device)


def run_epoch(model, dataset, cfg, device, optimizer=None, weights=None, epoch=0):
    """Training pass if `optimizer` is given, else evaluation (no GCL, no shuffling)."""
    is_train = optimizer is not None
    model.train(is_train)

    y_true, y_pred, y_probs = [], [], []
    totals = {"loss": 0.0, "ce_loss": 0.0, "gcl_loss": 0.0}
    n_seen = 0

    for seqs, labels in dataset.iterate_batches(cfg.batch_size, shuffle=is_train, epoch=epoch):
        seqs = [_to_device(s, device) for s in seqs]
        labels = labels.to(device)

        with torch.set_grad_enabled(is_train):
            logits = model(seqs)[0]
            ce = F.cross_entropy(logits, labels, weight=weights)
            gcl = torch.zeros((), device=device)
            if is_train and cfg.lambda_gcl > 0 and len(seqs) >= 2:
                gcl = contrastive_loss(model, seqs, cfg.gcl_temperature,
                                       cfg.mask_prob, cfg.edge_drop_prob)
            loss = ce + cfg.lambda_gcl * gcl

        if is_train:
            optimizer.zero_grad()
            loss.backward()
            optimizer.step()

        n = len(seqs)
        totals["loss"] += loss.item() * n
        totals["ce_loss"] += ce.item() * n
        totals["gcl_loss"] += gcl.item() * n
        n_seen += n

        probs = F.softmax(logits.detach(), dim=-1).cpu()
        y_true.extend(labels.cpu().tolist())
        y_pred.extend(probs.argmax(dim=1).tolist())
        y_probs.extend(probs.tolist())

    metrics = {k: v / max(n_seen, 1) for k, v in totals.items()}
    metrics.update(compute_classification_metrics(y_true, y_pred, y_probs))
    return metrics


def main(cfg: TrainConfig):
    random.seed(cfg.seed)
    np.random.seed(cfg.seed)
    torch.manual_seed(cfg.seed)
    device = resolve_device(cfg.device)

    records = synthetic_records(cfg) if cfg.synthetic else load_manifest(cfg.manifest_path)
    split = load_or_create_split(records, cfg)
    train_set = ADNISubjectDataset(records_for(records, split["train"]), cfg)
    val_set = ADNISubjectDataset(records_for(records, split["val"]), cfg)
    test_set = ADNISubjectDataset(records_for(records, split["test"]), cfg)

    window_size, _ = window_params(cfg.window_seconds, cfg.stride_seconds, cfg.target_tr)
    model = STGTModel(
        window_size=window_size,
        gat_hidden=cfg.gat_hidden,
        d_model=cfg.d_model,
        gat_heads=cfg.gat_heads,
        transformer_heads=cfg.transformer_heads,
        transformer_layers=cfg.transformer_layers,
        transformer_ff=cfg.transformer_ff,
        classifier_hidden=cfg.classifier_hidden,
        dropout=cfg.dropout,
        proj_dim=cfg.proj_dim,
    ).to(device)
    optimizer = torch.optim.Adam(model.parameters(), lr=cfg.lr, weight_decay=cfg.weight_decay)
    weights = class_weights(train_set.records, device) if cfg.class_weighted_loss else None

    best_f1, best_state, best_epoch, best_val = -1.0, None, 0, None
    for epoch in range(1, cfg.epochs + 1):
        tr = run_epoch(model, train_set, cfg, device, optimizer, weights, epoch)
        va = run_epoch(model, val_set, cfg, device, weights=weights)
        print(
            f"Epoch {epoch}/{cfg.epochs} | "
            f"train loss {tr['loss']:.4f} (CE {tr['ce_loss']:.4f}, GCL {tr['gcl_loss']:.4f}) "
            f"f1 {tr['f1']:.3f} | val loss {va['loss']:.4f} f1 {va['f1']:.3f} "
            f"bal-acc {va['balanced_accuracy']:.3f} auc {va['auc_roc']:.3f}"
        )
        if va["f1"] > best_f1:
            best_f1, best_epoch, best_val = va["f1"], epoch, va
            best_state = {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}

    model.load_state_dict(best_state)
    test = run_epoch(model, test_set, cfg, device, weights=weights)
    print(
        f"Best epoch {best_epoch} (val f1 {best_f1:.3f}) | test f1 {test['f1']:.3f} "
        f"bal-acc {test['balanced_accuracy']:.3f} auc {test['auc_roc']:.3f}"
    )

    path = Path(cfg.checkpoint_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    torch.save(
        {
            "model_state": best_state,
            "config": asdict(cfg),
            "window_size": window_size,
            "best_epoch": best_epoch,
            "val_metrics": best_val,
            "test_metrics": test,
        },
        path,
    )
    print(f"Checkpoint saved to {path}")
    return model, {"val": best_val, "test": test}


if __name__ == "__main__":
    main(TrainConfig())
