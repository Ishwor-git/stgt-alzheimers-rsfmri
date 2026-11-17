"""Shared pytest fixtures. Tiny sizes so every test runs in seconds on CPU."""

import sys
from pathlib import Path

import numpy as np
import pytest
import torch

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.graph.graph_construction import build_dynamic_graph_sequence  # noqa: E402
from src.model.stgt_model import STGTModel  # noqa: E402

N_ROIS = 20
WINDOW = 10   # volumes -> T=60 gives 11 windows, T=40 gives 7
STRIDE = 5
TOP_K = 4
D_MODEL = 8


@pytest.fixture
def make_seq():
    """make_seq(T, seed) -> graph sequence with N_ROIS nodes and WINDOW-long features."""
    def _make(T, seed):
        rng = np.random.default_rng(seed)
        return build_dynamic_graph_sequence(rng.standard_normal((N_ROIS, T)), WINDOW, STRIDE, TOP_K)
    return _make


@pytest.fixture
def tiny_model():
    torch.manual_seed(0)
    return STGTModel(
        window_size=WINDOW,
        gat_hidden=8,
        d_model=D_MODEL,
        gat_heads=2,
        transformer_heads=2,
        transformer_layers=1,
        transformer_ff=16,
        classifier_hidden=8,
        proj_dim=8,
    )
