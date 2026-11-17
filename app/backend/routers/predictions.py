"""Queue predictions, poll their status, fetch full explanations and PDF reports."""

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.common.constants.prediction_status import (
    PREDICTION_STATUS_DONE,
    PREDICTION_STATUS_QUEUED,
    PREDICTION_STATUS_RUNNING,
)

from ..db.models import Prediction, Scan
from ..db.session import get_db
from ..schemas.explanation_out import ExplanationOut
from ..schemas.prediction_out import PredictionOut
from ..services.pdf_report import get_or_create_report
from ..services.prediction_runner import queue_prediction, run_prediction
from ..settings import Settings, get_settings

router = APIRouter(tags=["predictions"])


def get_model_service(request: Request):
    service = getattr(request.app.state, "model_service", None)
    if service is None:
        raise HTTPException(503, "No trained model is loaded; predictions are unavailable")
    return service


def _scan_or_404(db, scan_id):
    scan = db.get(Scan, scan_id)
    if scan is None:
        raise HTTPException(404, f"Scan {scan_id} not found")
    return scan


def _prediction_or_404(db, prediction_id):
    pred = db.get(Prediction, prediction_id)
    if pred is None:
        raise HTTPException(404, f"Prediction {prediction_id} not found")
    return pred


@router.post("/scans/{scan_id}/predictions", response_model=PredictionOut, status_code=202)
def create_prediction(scan_id: int, request: Request, background: BackgroundTasks,
                      db: Session = Depends(get_db), settings: Settings = Depends(get_settings),
                      service=Depends(get_model_service)):
    """Queue inference + GB-IG explanation for a scan. Poll GET /predictions/{id}."""
    scan = _scan_or_404(db, scan_id)
    if scan.n_rois != service.graph_settings["n_rois"]:
        raise HTTPException(409, f"Scan has {scan.n_rois} ROIs; the loaded model expects "
                                 f"{service.graph_settings['n_rois']}")
    active = db.scalars(select(Prediction).where(
        Prediction.scan_id == scan_id,
        Prediction.status.in_([PREDICTION_STATUS_QUEUED, PREDICTION_STATUS_RUNNING]))).first()
    if active is not None:
        return PredictionOut.from_row(active)

    pred = queue_prediction(db, scan_id, service.version)
    background.add_task(run_prediction, pred.id, request.app.state.session_factory,
                        service, settings.storage_dir)
    return PredictionOut.from_row(pred)


@router.get("/scans/{scan_id}/predictions", response_model=list[PredictionOut])
def list_scan_predictions(scan_id: int, db: Session = Depends(get_db)):
    """Prediction history for a scan, newest first."""
    _scan_or_404(db, scan_id)
    preds = db.scalars(select(Prediction).where(Prediction.scan_id == scan_id)
                       .order_by(Prediction.id.desc())).all()
    return [PredictionOut.from_row(p) for p in preds]


@router.get("/predictions/{prediction_id}", response_model=PredictionOut)
def get_prediction(prediction_id: int, db: Session = Depends(get_db)):
    return PredictionOut.from_row(_prediction_or_404(db, prediction_id))


@router.get("/predictions/{prediction_id}/explanation", response_model=ExplanationOut)
def get_explanation(prediction_id: int, db: Session = Depends(get_db)):
    pred = _prediction_or_404(db, prediction_id)
    if pred.status != PREDICTION_STATUS_DONE:
        raise HTTPException(409, f"Prediction {prediction_id} is {pred.status}; "
                                 "explanation is available once it is done")
    return ExplanationOut.from_row(pred)


@router.get("/predictions/{prediction_id}/report.pdf", response_class=FileResponse)
def get_report_pdf(prediction_id: int, db: Session = Depends(get_db),
                   settings: Settings = Depends(get_settings)):
    """PDF report (generated on first request, then served from storage)."""
    pred = _prediction_or_404(db, prediction_id)
    if pred.status != PREDICTION_STATUS_DONE:
        raise HTTPException(409, f"Prediction {prediction_id} is {pred.status}; "
                                 "the report is available once it is done")
    path = get_or_create_report(db, settings, pred)
    return FileResponse(path, media_type="application/pdf",
                        filename=f"stgt_prediction_{prediction_id}.pdf")
