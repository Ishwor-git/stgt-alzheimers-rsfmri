"""create_app: startup with/without a checkpoint, restart cleanup, health, CORS."""

import pytest
from fastapi.testclient import TestClient

from app.backend.db.models import Prediction, Scan
from app.backend.main import create_app
from stgt_common.constants.disclaimer import DISCLAIMER


def _started(settings, **kw):
    client = TestClient(create_app(settings, **kw))
    client.__enter__()
    return client


def test_health_without_model(client_no_model):
    h = client_no_model.get("/api/health").json()
    assert h["status"] == "ok" and h["database_ok"]
    assert h["model_loaded"] is False and h["model_version"] is None
    assert h["graph_settings"]["n_rois"] == 216 and h["graph_settings"]["window_seconds"] == 90.0
    assert h["disclaimer"] == DISCLAIMER


def test_health_with_model(client, tiny_service):
    h = client.get("/api/health").json()
    assert h["model_loaded"] and h["model_version"] == tiny_service.version
    assert h["graph_settings"] == tiny_service.graph_settings


def test_real_loader(backend_settings, tiny_checkpoint):
    with_ckpt = backend_settings.model_copy(update={"checkpoint_path": tiny_checkpoint,
                                                    "device": "cpu"})
    c = _started(with_ckpt)
    assert c.get("/api/health").json()["model_loaded"] is True
    c.__exit__(None, None, None)

    missing = backend_settings.model_copy(update={"checkpoint_path": tiny_checkpoint.with_name("none.pt")})
    c = _started(missing)
    assert c.get("/api/health").json()["model_loaded"] is False
    c.__exit__(None, None, None)


def test_corrupt_checkpoint_fails_startup(backend_settings, tmp_path):
    bad = tmp_path / "bad.pt"
    bad.write_bytes(b"not a checkpoint")
    settings = backend_settings.model_copy(update={"checkpoint_path": bad, "device": "cpu"})
    with pytest.raises(Exception):
        with TestClient(create_app(settings)):
            pass


def test_restart_fails_interrupted_jobs(make_client):
    first = make_client(None)
    with first.app.state.session_factory() as db:
        scan = Scan(file_path="uploads/x.npz", sha256="0" * 64, n_rois=216,
                    n_volumes=140, tr=3.0, duration_s=420.0)
        scan.predictions.append(Prediction(model_version="v"))
        db.add(scan)
        db.commit()
        pid = scan.predictions[0].id

    second = make_client(None)          # same storage folder -> same DB
    pred = second.get(f"/api/predictions/{pid}").json()
    assert pred["status"] == "failed" and "restart" in pred["error"]


def test_cors(client):
    ok = client.get("/api/health", headers={"Origin": "http://localhost:5173"})
    assert ok.headers.get("access-control-allow-origin") == "http://localhost:5173"
    bad = client.get("/api/health", headers={"Origin": "http://evil.example"})
    assert "access-control-allow-origin" not in bad.headers
