"""
Metadata for one ROI of the atlas (see atlas.py).
"""

from dataclasses import dataclass
from typing import Optional

from stgt_common.constants.atlas import NETWORK_FULL_NAMES


@dataclass(frozen=True)
class RoiInfo:
    index: int                 # 0-based ROI index (= row in the N x T matrix)
    label: str                 # full atlas label
    hemisphere: Optional[str]  # "LH" / "RH" / None
    network: str               # e.g. "Default", "Subcortex"; "Unknown" if unparsed
    region: Optional[str]      # e.g. "pCunPCC", "HIP"; None if absent

    @property
    def network_full_name(self) -> str:
        return NETWORK_FULL_NAMES.get(self.network, self.network)
