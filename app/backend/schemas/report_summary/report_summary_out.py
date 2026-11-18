"""Top ROIs / windows / connections of a finished prediction."""

from pydantic import BaseModel

from .connectivity_importance_out import ConnectivityImportanceOut
from .explanation_summary_out import ExplanationSummaryOut
from .roi_importance_out import RoiImportanceOut
from .temporal_importance_out import TemporalImportanceOut


class ReportSummaryOut(BaseModel):
    roi_importance: RoiImportanceOut
    temporal_importance: TemporalImportanceOut
    connectivity_importance: ConnectivityImportanceOut
    explanation_summary: ExplanationSummaryOut
    disclaimer: str
