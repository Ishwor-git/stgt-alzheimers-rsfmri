"""
Training loop
--------------
    L_total = L_CE (class-weighted, on logits) + lambda * L_NT-Xent

Participant-level train/val/test split (saved and reused), best epoch
selected by validation macro-F1, best checkpoint evaluated once on test.
The best weights stay in RAM; the checkpoint is written once, at the end.

Pause / resume: Ctrl+C, SIGTERM or a crash saves the state of the last
finished epoch to cfg.resume_path (see resume_state.py); running the script
again continues from there. --fresh discards a saved state.

Run from the repo root:  python -m src.training.train [--fresh]
"""

import argparse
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
from .interrupts import sigterm_as_interrupt
from .losses import contrastive_loss
from .resume_state import (
    best_from,
    check_compatible,
    cpu_copy,
    load_resume_state,
    save_resume_state,
    set_rng_state,
    snapshot,
)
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


def _restore(path, cfg, model, optimizer):
    """Loads a paused run into model/optimizer/RNGs; returns (snapshot, best dict)."""
    state = load_resume_state(path)
    check_compatible(state["config"], asdict(cfg), path)
    model.load_state_dict(state["model_state"])
    optimizer.load_state_dict(state["optimizer_state"])
    set_rng_state(state["rng"])
    print(f"Resuming from {path}: epoch {state['epoch']} of {cfg.epochs} finished, "
          f"best val f1 {state['best_f1']:.3f} (epoch {state['best_epoch']})")
    return state, best_from(state)


def _save_on_stop(path, last):
    """Called while an interrupt/error propagates; never hides the original exception."""
    if last is None:
        print("Training stopped before the first epoch finished; nothing to save.")
        return
    try:
        save_resume_state(path, last)
        print(f"Training paused after epoch {last['epoch']}; state saved to {path}. "
              f"Run the script again to resume (or with --fresh to start over).")
    except Exception as exc:  # noqa: BLE001 -- report, then let the original error surface
        print(f"Could not save the resume state to {path}: {exc}")


def main(cfg: TrainConfig, fresh: bool = False):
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

    resume_path = Path(cfg.resume_path)
    if fresh and resume_path.exists():
        resume_path.unlink()
        print(f"--fresh: discarded the paused training state {resume_path}")

    # `last` is the in-RAM snapshot of the last finished epoch; written to disk only on stop.
    last, best = None, {"f1": -1.0, "epoch": 0, "state": None, "val_metrics": None}
    if resume_path.exists():
        last, best = _restore(resume_path, cfg, model, optimizer)

    try:
        with sigterm_as_interrupt():
            for epoch in range(last["epoch"] + 1 if last else 1, cfg.epochs + 1):
                tr = run_epoch(model, train_set, cfg, device, optimizer, weights, epoch)
                va = run_epoch(model, val_set, cfg, device, weights=weights)
                print(
                    f"Epoch {epoch}/{cfg.epochs} | "
                    f"train loss {tr['loss']:.4f} (CE {tr['ce_loss']:.4f}, GCL {tr['gcl_loss']:.4f}) "
                    f"f1 {tr['f1']:.3f} | val loss {va['loss']:.4f} f1 {va['f1']:.3f} "
                    f"bal-acc {va['balanced_accuracy']:.3f} auc {va['auc_roc']:.3f}"
                )
                model_state = cpu_copy(model.state_dict())
                if va["f1"] > best["f1"]:
                    best = {"f1": va["f1"], "epoch": epoch, "state": model_state, "val_metrics": va}
                last = snapshot(epoch, model_state, optimizer, best, asdict(cfg))

            # Inside the try: a failure here resumes straight to the test step (no epochs left).
            if best["state"] is None:
                raise ValueError(f"No epoch was trained (epochs={cfg.epochs})")
            model.load_state_dict(best["state"])
            test = run_epoch(model, test_set, cfg, device, weights=weights)
            print(
                f"Best epoch {best['epoch']} (val f1 {best['f1']:.3f}) | test f1 {test['f1']:.3f} "
                f"bal-acc {test['balanced_accuracy']:.3f} auc {test['auc_roc']:.3f}"
            )

            path = Path(cfg.checkpoint_path)
            path.parent.mkdir(parents=True, exist_ok=True)
            torch.save(
                {
                    "model_state": best["state"],
                    "config": asdict(cfg),
                    "window_size": window_size,
                    "best_epoch": best["epoch"],
                    "val_metrics": best["val_metrics"],
                    "test_metrics": test,
                },
                path,
            )
            print(f"Checkpoint saved to {path}")
    except BaseException:  # Ctrl+C, SIGTERM, or any crash: keep the finished epochs
        _save_on_stop(resume_path, last)
        raise

    resume_path.unlink(missing_ok=True)  # finished: the next run starts fresh
    return model, {"val": best["val_metrics"], "test": test}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Train STGT (pause with Ctrl+C, rerun to resume).")
    parser.add_argument("--fresh", action="store_true",
                        help="discard a paused training state and start from epoch 1")
    main(TrainConfig(), fresh=parser.parse_args().fresh)
