"""One row per atlas ROI (Schaefer-200 + Tian S1 = 216). Read-only after seeding."""

from typing import Optional

from sqlalchemy import Float, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from ..base import Base


class AtlasRoi(Base):
    __tablename__ = "atlas_rois"

    # Row of the (n_rois, T) matrix the model sees -- not auto-generated
    index: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=False)
    label: Mapped[str] = mapped_column(String(64), unique=True)
    hemisphere: Mapped[Optional[str]] = mapped_column(String(2))   # "LH" / "RH" / None
    network: Mapped[str] = mapped_column(String(32))               # e.g. "Default", "Subcortex"
    region: Mapped[Optional[str]] = mapped_column(String(32))      # e.g. "pCunPCC", "HIP"
    # Parcel centroid in MNI152 mm (for the 3D brain view)
    mni_x: Mapped[float] = mapped_column(Float)
    mni_y: Mapped[float] = mapped_column(Float)
    mni_z: Mapped[float] = mapped_column(Float)
