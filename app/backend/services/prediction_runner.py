"""
Prediction jobs
----------------
queue_prediction creates a 'queued' row; run_prediction (a BackgroundTasks
job, own DB session) moves it to running -> done | failed. Jobs live in
memory only, so fail_interrupted marks leftovers as failed at startup.
"""

import logging

import numpy as np
from sqlalchemy import select

from app.common.constants.prediction_status import (
    PREDICTION_STATUS_DONE,
    PREDICTION_STATUS_FAILED,
    PREDICTION_STATUS_QUEUED,
    PREDICTION_STATUS_RUNNING,
)
from stgt_common.constants.scan_file import NPZ_TIMESERIES_KEY, NPZ_TR_KEY

from ..db.base import utc_now
from ..db.models import Prediction

logger = logging.getLogger(__name__)

MAX_ERROR_CHARS = 2000


def queue_prediction(db, scan_id, model_version):
    pred = Prediction(scan_id=scan_id, model_version=model_version)
    db.add(pred)
    db.commit()
    return pred


def run_prediction(prediction_id, session_factory, model_service, storage_dir):
    with session_factory() as db:
        pred = db.get(Prediction, prediction_id)
        if pred is None or pred.status != PREDICTION_STATUS_QUEUED:
            return
        pred.status, pred.started_at = PREDICTION_STATUS_RUNNING, utc_now()
        pred.model_version = model_service.version
        db.commit()
        try:
            with np.load(storage_dir / pred.scan.file_path, allow_pickle=False) as npz:
                ts, tr = npz[NPZ_TIMESERIES_KEY], float(npz[NPZ_TR_KEY])
            out = model_service.predict_and_explain(ts, tr)
            pred.probabilities = out["prediction"]["class_probabilities"]
            pred.predicted_class = out["prediction"]["predicted_class"]
            pred.explained_class = out["explained_class"]
            pred.completeness_error = out["completeness_error"]
            pred.explanation = out["explanation"]
            pred.status = PREDICTION_STATUS_DONE
        except Exception as exc:
            db.rollback()
            logger.exception("Prediction %s failed", prediction_id)
            pred.status = PREDICTION_STATUS_FAILED
            pred.error = f"{type(exc).__name__}: {exc}"[:MAX_ERROR_CHARS]
        pred.finished_at = utc_now()
        db.commit()


def fail_interrupted(db):
    """Mark queued/running rows left by a previous process as failed. Returns count."""
    stuck = db.scalars(select(Prediction).where(
        Prediction.status.in_([PREDICTION_STATUS_QUEUED, PREDICTION_STATUS_RUNNING]))).all()
    for pred in stuck:
        pred.status = PREDICTION_STATUS_FAILED
        pred.error = "Interrupted by server restart; please re-run."
        pred.finished_at = utc_now()
    db.commit()
    return len(stuck)
