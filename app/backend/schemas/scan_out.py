"""Response model for an uploaded scan (no server paths or hashes)."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, field_serializer

from .time_utils import as_utc


class ScanOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    subject_label: Optional[str]   # pseudonymous ID only
    n_rois: int
    n_volumes: int
    tr: float                      # seconds
    duration_s: float
    uploaded_at: datetime          # UTC

    @field_serializer("uploaded_at")
    def _utc(self, value):
        return as_utc(value)
