"""Upload and browse preprocessed scans."""

from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Request, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.common.constants.upload import SUBJECT_LABEL_RE

from ..db.models import Scan
from ..db.session import get_db
from ..schemas.scan_out import ScanOut
from ..schemas.scan_upload_out import ScanUploadOut
from ..services.scan_storage import store_scan
from ..services.upload_error import UploadError
from ..services.upload_validation import MB, validate_npz
from ..settings import Settings, get_settings

router = APIRouter(prefix="/scans", tags=["scans"])


@router.post("", response_model=ScanUploadOut, status_code=201)
def upload_scan(request: Request, file: UploadFile = File(...),
                subject_label: Optional[str] = Form(None),
                db: Session = Depends(get_db), settings: Settings = Depends(get_settings)):
    """Upload a preprocessed scan (.npz with 'roi_timeseries' (216, T) and 'tr')."""
    if subject_label is not None and not SUBJECT_LABEL_RE.fullmatch(subject_label):
        raise HTTPException(422, "subject_label must be a pseudonymous ID "
                                 "(letters, digits, _ . -; max 64), never a name")
    data = file.file.read(settings.max_upload_mb * MB + 1)
    graph = request.app.state.graph_settings
    try:
        ts, tr = validate_npz(data, file.filename, n_rois=graph["n_rois"],
                              window_seconds=graph["window_seconds"],
                              target_tr=graph["target_tr"],
                              max_upload_mb=settings.max_upload_mb)
    except UploadError as exc:
        raise HTTPException(exc.status_code, str(exc)) from None
    scan, duplicates = store_scan(db, settings, ts, tr, subject_label)
    return ScanUploadOut(**ScanOut.model_validate(scan).model_dump(), duplicate_scan_ids=duplicates)


@router.get("", response_model=list[ScanOut])
def list_scans(limit: int = Query(50, ge=1, le=500), offset: int = Query(0, ge=0),
               db: Session = Depends(get_db)):
    """Scans, newest first."""
    return db.scalars(select(Scan).order_by(Scan.id.desc()).limit(limit).offset(offset)).all()


@router.get("/{scan_id}", response_model=ScanOut)
def get_scan(scan_id: int, db: Session = Depends(get_db)):
    scan = db.get(Scan, scan_id)
    if scan is None:
        raise HTTPException(404, f"Scan {scan_id} not found")
    return scan
