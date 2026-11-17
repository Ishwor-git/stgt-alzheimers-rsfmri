"""
Backend fixtures: the real app (create_app) on a temporary storage folder,
with the tiny model injected instead of a trained checkpoint.
"""

import io
from dataclasses import asdict

import numpy as np
import pytest
import torch
from fastapi.testclient import TestClient

from app.backend.main import create_app
from app.backend.services.model_service import ModelService
from app.backend.settings import Settings
from src.training.config import TrainConfig


@pytest.fixture
def backend_settings(tmp_path):
    return Settings(storage_dir=tmp_path / "storage")


@pytest.fixture
def tiny_checkpoint(tmp_path, tiny_model):
    """tiny_model saved like train.main does; 30 s windows at TR 3 s = its 10-volume input."""
    cfg = TrainConfig(gat_hidden=8, d_model=8, gat_heads=2, transformer_heads=2,
                      transformer_layers=1, transformer_ff=16, classifier_hidden=8, proj_dim=8,
                      window_seconds=30.0, stride_seconds=15.0, target_tr=3.0, top_k_edges=4)
    path = tmp_path / "tiny_ckpt.pt"
    torch.save({"model_state": tiny_model.state_dict(), "config": asdict(cfg), "window_size": 10,
                "best_epoch": 1, "val_metrics": {}, "test_metrics": {}}, path)
    return path


@pytest.fixture
def tiny_service(tiny_checkpoint, backend_settings):
    return ModelService(tiny_checkpoint, backend_settings.resources_dir, device="cpu",
                        gbig_steps=4, gbig_batch_steps=4)


@pytest.fixture
def make_client(backend_settings):
    """make_client(model_service) -> started TestClient of the real app; None = no checkpoint."""
    clients = []

    def _make(model_service):
        app = create_app(backend_settings, model_service_loader=lambda _settings: model_service)
        client = TestClient(app)
        client.__enter__()            # runs the lifespan startup (DB, atlas, model)
        clients.append(client)
        return client

    yield _make
    for c in clients:
        c.__exit__(None, None, None)


@pytest.fixture
def client(make_client, tiny_service):
    return make_client(tiny_service)


@pytest.fixture
def client_no_model(make_client):
    return make_client(None)


@pytest.fixture
def make_npz():
    """make_npz(n_vols=140, tr=3.0, n_rois=216, seed=0) -> npz bytes of a random scan."""
    def _make(n_vols=140, tr=3.0, n_rois=216, seed=0):
        rng = np.random.default_rng(seed)
        buf = io.BytesIO()
        np.savez(buf, roi_timeseries=rng.standard_normal((n_rois, n_vols)), tr=np.float64(tr))
        return buf.getvalue()
    return _make
