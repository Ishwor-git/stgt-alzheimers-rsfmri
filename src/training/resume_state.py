"""
Training resume state
----------------------
Pause/resume for src.training.train. At the end of every epoch the loop keeps
an in-RAM snapshot (model, optimizer, best-so-far, RNG states, config). Only
when training stops early (Ctrl+C, SIGTERM or a Python error) is that
snapshot written to disk; the next run continues from the epoch after it,
exactly as an uninterrupted run would (same batches, augmentations, dropout).

A hard kill (kill -9, OOM killer, power loss, Colab disconnect) cannot run
any save code, so progress since the start (or the last resume) is lost then.

Files are written atomically (temp file + rename) and loaded with
torch.load(weights_only=True): plain tensors and Python values only, no pickled code.
"""

import json
import os
import random
from pathlib import Path

import numpy as np
import torch

FORMAT_VERSION = 1
# Settings that may differ between the paused and the resumed run.
RESUMABLE_CHANGES = ("epochs", "device")


def cpu_copy(obj):
    """Detached CPU copy of a (nested) state dict; non-tensor values are kept as-is."""
    if torch.is_tensor(obj):
        return obj.detach().cpu().clone()
    if isinstance(obj, dict):
        return {k: cpu_copy(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return type(obj)(cpu_copy(v) for v in obj)
    return obj


def rng_state():
    """Python, NumPy, torch CPU and CUDA generator states."""
    _, keys, pos, has_gauss, cached = np.random.get_state()
    return {
        "python": random.getstate(),
        "numpy": {"keys": torch.from_numpy(keys.astype(np.int64)), "pos": int(pos),
                  "has_gauss": int(has_gauss), "cached_gaussian": float(cached)},
        "torch": torch.get_rng_state(),
        "cuda": torch.cuda.get_rng_state_all() if torch.cuda.is_available() else [],
    }


def set_rng_state(state):
    random.setstate(state["python"])
    np_state = state["numpy"]
    np.random.set_state(("MT19937", np_state["keys"].numpy().astype(np.uint32), np_state["pos"],
                         np_state["has_gauss"], np_state["cached_gaussian"]))
    torch.set_rng_state(state["torch"])
    # Only restorable on the same number of GPUs; otherwise the (seeded) current state is kept.
    if state["cuda"] and torch.cuda.is_available() and torch.cuda.device_count() == len(state["cuda"]):
        torch.cuda.set_rng_state_all(state["cuda"])


def snapshot(epoch, model_state, optimizer, best, config):
    """
    Everything needed to continue after `epoch`, taken right after it finished.

    model_state : CPU copy of the model's state dict at the end of `epoch`
    best        : dict f1, epoch, state (CPU state dict or None), val_metrics (dict or None)
    config      : asdict(TrainConfig)
    """
    return {
        "format": FORMAT_VERSION,
        "epoch": epoch,
        "model_state": model_state,
        "optimizer_state": cpu_copy(optimizer.state_dict()),
        "best_f1": best["f1"],
        "best_epoch": best["epoch"],
        "best_state": best["state"],
        # JSON: metrics hold NumPy scalars, which weights_only loading refuses.
        "best_val_json": json.dumps(best["val_metrics"]),
        "rng": rng_state(),
        "config": config,
    }


def best_from(state):
    """The best-so-far dict of a loaded snapshot (inverse of snapshot's best fields)."""
    return {"f1": state["best_f1"], "epoch": state["best_epoch"], "state": state["best_state"],
            "val_metrics": json.loads(state["best_val_json"])}


def save_resume_state(path, state):
    """Atomic write: a crash while saving never corrupts the previous file."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    with open(tmp, "wb") as f:
        torch.save(state, f)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def load_resume_state(path):
    state = torch.load(path, map_location="cpu", weights_only=True)
    if state.get("format") != FORMAT_VERSION:
        raise ValueError(f"{path}: unsupported resume-state format {state.get('format')!r} "
                         f"(expected {FORMAT_VERSION}); run with --fresh to start over")
    return state


def check_compatible(saved_config, config, path):
    """Raises ValueError listing settings that changed (other than RESUMABLE_CHANGES)."""
    keys = sorted((set(saved_config) | set(config)) - set(RESUMABLE_CHANGES))
    changed = [f"{k}: {saved_config.get(k)!r} -> {config.get(k)!r}"
               for k in keys if saved_config.get(k) != config.get(k)]
    if changed:
        raise ValueError(
            f"The paused training state in {path} was made with different settings:\n  "
            + "\n  ".join(changed)
            + "\nRestore those settings to resume, or run with --fresh to start over.")
