"""One of the most important ROIs in a report summary."""

from typing import Literal, Optional

from pydantic import BaseModel


class TopRoiOut(BaseModel):
    roi_index: int                              # row of the (216, T) matrix
    label: str
    hemisphere: Optional[str]                   # "LH" / "RH"; None for midline/placeholder
    network: str                                # full network name
    importance: float                           # [0, 1], max-normalised
    direction: Literal["supports", "opposes"]   # relative to the explained class
