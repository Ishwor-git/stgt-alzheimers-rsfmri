"""
Checkpoint loading
-------------------
Rebuilds a trained STGTModel from a checkpoint written by
src.training.train.main: a dict with 'model_state', 'config' (TrainConfig as
a dict) and 'window_size'. The architecture comes from the checkpoint's own
config, never from current defaults.

SECURITY: checkpoints contain pickled objects (torch.load with
weights_only=False). Only load files produced by this project's training
code -- never user uploads.
"""

from pathlib import Path

import torch

from ..common.constants.model_config import GRAPH_CONFIG_KEYS, MODEL_CONFIG_KEYS
from ..model.stgt_model import STGTModel

REQUIRED_KEYS = ("model_state", "config", "window_size")


def load_checkpoint(path, device="cpu"):
    """
    Returns
    -------
    model       : STGTModel in eval mode on `device`
    config      : dict, the TrainConfig used for training (graph settings included)
    window_size : int, window length in volumes (GAT input size)
    """
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"No checkpoint at {path}")

    ckpt = torch.load(path, map_location=device, weights_only=False)  # own files only
    missing = [k for k in REQUIRED_KEYS if k not in ckpt]
    if missing:
        raise ValueError(f"{path} is not an STGT checkpoint (missing {missing})")

    config = ckpt["config"]
    window_size = int(ckpt["window_size"])
    model = STGTModel(window_size=window_size, **{k: config[k] for k in MODEL_CONFIG_KEYS})
    model.load_state_dict(ckpt["model_state"])  # strict: fails on any mismatch
    model.to(device).eval()
    return model, config, window_size


def graph_settings(config):
    """Graph-construction settings a checkpoint was trained with (dict)."""
    return {k: config[k] for k in GRAPH_CONFIG_KEYS}
