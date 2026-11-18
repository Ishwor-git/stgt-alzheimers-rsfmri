"""One of the most important ROI-ROI connections in a report summary."""

from pydantic import BaseModel


class TopConnectionOut(BaseModel):
    roi1: str                       # ROI labels (see /api/atlas)
    roi2: str
    importance: float               # [0, 1], max-normalised
