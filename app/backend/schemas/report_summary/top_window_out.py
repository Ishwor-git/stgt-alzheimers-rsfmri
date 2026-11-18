"""One of the most important time windows in a report summary."""

from typing import Optional

from pydantic import BaseModel


class TopWindowOut(BaseModel):
    window: int                     # window index
    score: float                    # [0, 1], max-normalised
    start_s: Optional[float] = None  # seconds from scan start
    end_s: Optional[float] = None
