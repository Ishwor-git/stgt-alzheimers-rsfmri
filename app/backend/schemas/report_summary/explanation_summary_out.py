"""Report section: headline numbers. Research output, not a diagnosis."""

from typing import Literal, Optional

from pydantic import BaseModel


class ExplanationSummaryOut(BaseModel):
    subject_id: Optional[str]                   # pseudonymous; None when not given
    predicted_class: str
    class_probabilities: dict[str, float]
    disclaimer: str
    explained_class: str
    explained_class_probability: float
    completeness_error: float
    atlas_labels: Literal["atlas", "placeholder"]
    top_roi: Optional[str]
