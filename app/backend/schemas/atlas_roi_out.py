"""Response model for one atlas ROI."""

from typing import Optional

from pydantic import BaseModel, ConfigDict, computed_field

from stgt_common.constants.atlas import NETWORK_FULL_NAMES


class AtlasRoiOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    index: int                  # row of the (216, T) matrix
    label: str
    hemisphere: Optional[str]   # "LH" / "RH"
    network: str
    region: Optional[str]
    mni_x: float                # parcel centroid, MNI152 mm
    mni_y: float
    mni_z: float

    @computed_field
    @property
    def network_full_name(self) -> str:
        return NETWORK_FULL_NAMES.get(self.network, self.network)
