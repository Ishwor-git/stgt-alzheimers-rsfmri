"""DB layer: table creation, relationships, constraints, cascades (temp SQLite per test)."""

import pytest
from sqlalchemy import inspect
from sqlalchemy.exc import IntegrityError

from app.backend.db.models import Prediction, Report, Scan
from app.backend.db.session import init_db
from app.backend.settings import Settings


@pytest.fixture
def settings(tmp_path):
    return Settings(storage_dir=tmp_path / "storage")


@pytest.fixture
def db(settings):
    session = init_db(settings)()
    yield session
    session.close()


def _scan(**overrides):
    fields = dict(
        subject_label="RID-0001",
        file_path="uploads/x.npz",
        sha256="0" * 64,
        n_rois=216,
        n_volumes=140,
        tr=3.0,
        duration_s=420.0,
    )
    fields.update(overrides)
    return Scan(**fields)


def test_init_creates_tables_and_folders(settings, db):
    tables = set(inspect(db.get_bind()).get_table_names())
    assert {"atlas_rois", "scans", "predictions", "reports"} <= tables
    assert settings.uploads_dir.is_dir()
    assert settings.reports_dir.is_dir()


def test_scan_prediction_report_roundtrip(db):
    scan = _scan()
    pred = Prediction(model_version="abc123", probabilities={"NC": 0.2, "MCI": 0.5, "AD": 0.3})
    scan.predictions.append(pred)
    pred.report = Report(pdf_path="reports/1.pdf")
    db.add(scan)
    db.commit()
    db.expire_all()

    loaded = db.get(Scan, scan.id)
    assert loaded.uploaded_at is not None
    assert len(loaded.predictions) == 1
    p = loaded.predictions[0]
    assert p.status == "queued"
    assert p.probabilities == {"NC": 0.2, "MCI": 0.5, "AD": 0.3}
    assert p.created_at is not None
    assert p.report.pdf_path == "reports/1.pdf"


def test_foreign_keys_enforced(db):
    db.add(Prediction(scan_id=999, model_version="abc123"))
    with pytest.raises(IntegrityError):
        db.commit()


def test_invalid_status_rejected(db):
    scan = _scan()
    scan.predictions.append(Prediction(model_version="abc123", status="complete"))
    db.add(scan)
    with pytest.raises(IntegrityError):
        db.commit()


def test_deleting_scan_cascades(db):
    scan = _scan()
    pred = Prediction(model_version="abc123")
    pred.report = Report(pdf_path="reports/1.pdf")
    scan.predictions.append(pred)
    db.add(scan)
    db.commit()

    db.delete(scan)
    db.commit()
    assert db.query(Prediction).count() == 0
    assert db.query(Report).count() == 0


def test_one_report_per_prediction(db):
    scan = _scan()
    pred = Prediction(model_version="abc123")
    scan.predictions.append(pred)
    db.add(scan)
    db.commit()

    db.add_all([Report(prediction_id=pred.id, pdf_path="a.pdf"),
                Report(prediction_id=pred.id, pdf_path="b.pdf")])
    with pytest.raises(IntegrityError):
        db.commit()
