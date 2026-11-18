"""Prediction status / result (polling and history). Research output, not a diagnosis."""

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, field_serializer

from stgt_common.constants.disclaimer import DISCLAIMER

from .report_summary.report_summary_out import ReportSummaryOut
from .time_utils import as_utc


class PredictionOut(BaseModel):
    id: int
    scan_id: int
    status: Literal["queued", "running", "done", "failed"]   # PREDICTION_STATUSES
    error: Optional[str]
    model_version: str
    class_probabilities: Optional[dict[str, float]]
    predicted_class: Optional[str]
    explained_class: Optional[str]                 # class GB-IG attributions refer to
    completeness_error: Optional[float]
    report_summary: Optional[ReportSummaryOut]     # top ROIs / windows / connections
    created_at: datetime
    started_at: Optional[datetime]
    finished_at: Optional[datetime]
    disclaimer: str = DISCLAIMER

    @field_serializer("created_at", "started_at", "finished_at")
    def _utc(self, value):
        return as_utc(value)

    @classmethod
    def from_row(cls, pred):
        return cls(
            id=pred.id, scan_id=pred.scan_id, status=pred.status, error=pred.error,
            model_version=pred.model_version, class_probabilities=pred.probabilities,
            predicted_class=pred.predicted_class, explained_class=pred.explained_class,
            completeness_error=pred.completeness_error,
            report_summary=pred.explanation["report"] if pred.explanation else None,
            created_at=pred.created_at, started_at=pred.started_at, finished_at=pred.finished_at,
        )
