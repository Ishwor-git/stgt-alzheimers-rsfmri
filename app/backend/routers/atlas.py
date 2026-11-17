"""Atlas reference data for the dashboard (ROI names, networks, 3D positions)."""

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db.models import AtlasRoi
from ..db.session import get_db
from ..schemas.atlas_roi_out import AtlasRoiOut

router = APIRouter(prefix="/atlas", tags=["atlas"])


@router.get("", response_model=list[AtlasRoiOut])
def list_atlas_rois(db: Session = Depends(get_db)):
    """All atlas ROIs ordered by index (= row of the uploaded time-series matrix)."""
    return db.scalars(select(AtlasRoi).order_by(AtlasRoi.index)).all()
