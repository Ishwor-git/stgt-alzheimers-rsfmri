"""load_checkpoint: round-trip of the format written by src.training.train.main."""

from dataclasses import asdict, replace

import pytest
import torch

from src.inference.checkpoint import graph_settings, load_checkpoint
from src.training.config import TrainConfig
from tests.shared import D_MODEL, WINDOW

# Matches the tiny_model fixture in conftest.py
TINY_CFG = TrainConfig(
    gat_hidden=8,
    d_model=D_MODEL,
    gat_heads=2,
    transformer_heads=2,
    transformer_layers=1,
    transformer_ff=16,
    classifier_hidden=8,
    proj_dim=8,
)


def _save(path, model, cfg):
    torch.save(
        {
            "model_state": model.state_dict(),
            "config": asdict(cfg),
            "window_size": WINDOW,
            "best_epoch": 1,
            "val_metrics": {},
            "test_metrics": {},
        },
        path,
    )


@pytest.fixture
def ckpt_path(tmp_path, tiny_model):
    path = tmp_path / "tiny.pt"
    _save(path, tiny_model, TINY_CFG)
    return path


def test_roundtrip_gives_identical_logits(ckpt_path, tiny_model, make_seq):
    model, config, window_size = load_checkpoint(ckpt_path)
    assert not model.training
    assert window_size == WINDOW
    assert config["d_model"] == D_MODEL
    assert config["window_seconds"] == TINY_CFG.window_seconds

    tiny_model.eval()
    seqs = [make_seq(60, 0), make_seq(40, 1)]
    with torch.no_grad():
        expected = tiny_model(seqs)[0]
        got = model(seqs)[0]
    assert torch.allclose(expected, got)


def test_missing_file_raises(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_checkpoint(tmp_path / "nope.pt")


def test_not_a_checkpoint_raises(tmp_path):
    path = tmp_path / "bad.pt"
    torch.save({"config": asdict(TINY_CFG), "window_size": WINDOW}, path)
    with pytest.raises(ValueError, match="model_state"):
        load_checkpoint(path)


def test_config_weight_mismatch_raises(tmp_path, tiny_model):
    path = tmp_path / "mismatch.pt"
    _save(path, tiny_model, replace(TINY_CFG, d_model=2 * D_MODEL))
    with pytest.raises(RuntimeError):
        load_checkpoint(path)


def test_graph_settings_from_config():
    g = graph_settings(asdict(TINY_CFG))
    assert g == {"n_rois": 216, "window_seconds": 90.0, "stride_seconds": 15.0,
                 "target_tr": 3.0, "top_k_edges": 10}
