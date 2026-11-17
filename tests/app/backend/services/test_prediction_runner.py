"""Prediction job lifecycle: queued -> running -> done | failed."""

import numpy as np
import pytest

from app.backend.db.models import Prediction
from app.backend.db.session import init_db
from app.backend.services.prediction_runner import fail_interrupted, queue_prediction, run_prediction
from app.backend.services.scan_storage import store_scan


@pytest.fixture
def session_factory(backend_settings):
    return init_db(backend_settings)


@pytest.fixture
def scan_id(session_factory, backend_settings):
    ts = np.random.default_rng(0).standard_normal((216, 60))
    with session_factory() as db:
        scan, _ = store_scan(db, backend_settings, ts, 3.0)
        return scan.id


def _run(pid, session_factory, service, settings):
    run_prediction(pid, session_factory, service, settings.storage_dir)
    with session_factory() as db:
        return db.get(Prediction, pid)


def test_queue_then_run_completes(session_factory, scan_id, tiny_service, backend_settings):
    with session_factory() as db:
        pid = queue_prediction(db, scan_id, "old-version").id
        assert db.get(Prediction, pid).status == "queued"

    pred = _run(pid, session_factory, tiny_service, backend_settings)
    assert pred.status == "done" and pred.error is None
    assert set(pred.probabilities) == {"NC", "MCI", "AD"}
    assert pred.predicted_class in {"NC", "MCI", "AD"}
    assert pred.explanation["maps"]["roi_importance"]
    assert pred.model_version == tiny_service.version
    assert pred.started_at <= pred.finished_at


def test_missing_file_fails_cleanly(session_factory, scan_id, tiny_service, backend_settings):
    with session_factory() as db:
        pid = queue_prediction(db, scan_id, "v").id
    for f in backend_settings.uploads_dir.iterdir():
        f.unlink()
    pred = _run(pid, session_factory, tiny_service, backend_settings)
    assert pred.status == "failed"
    assert pred.error.startswith("FileNotFoundError")
    assert pred.finished_at is not None


def test_done_job_is_not_rerun(session_factory, scan_id, tiny_service, backend_settings):
    with session_factory() as db:
        pid = queue_prediction(db, scan_id, "v").id
    first = _run(pid, session_factory, tiny_service, backend_settings)
    second = _run(pid, session_factory, tiny_service, backend_settings)
    assert second.finished_at == first.finished_at
    assert second.probabilities == first.probabilities


def test_fail_interrupted(session_factory, scan_id):
    with session_factory() as db:
        ids = [queue_prediction(db, scan_id, "v").id for _ in range(3)]
        db.get(Prediction, ids[1]).status = "running"
        db.get(Prediction, ids[2]).status = "done"
        db.commit()
        assert fail_interrupted(db) == 2
        statuses = [db.get(Prediction, i).status for i in ids]
    assert statuses == ["failed", "failed", "done"]
