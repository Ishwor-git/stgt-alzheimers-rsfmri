"""Shared pytest fixtures. Tiny sizes so every test runs in seconds on CPU."""

import numpy as np
import pytest
import torch

from src.graph.graph_construction import build_dynamic_graph_sequence
from src.model.stgt_model import STGTModel
from tests.shared import D_MODEL, N_ROIS, STRIDE, TOP_K, WINDOW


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
