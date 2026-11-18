"""Report section: spatial (ROI) importance."""

from pydantic import BaseModel

from .top_roi_out import TopRoiOut


class RoiImportanceOut(BaseModel):
    top_rois: list[TopRoiOut]
