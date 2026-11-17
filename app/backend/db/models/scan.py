"""One uploaded, validated ROI time-series file (preprocessed npz)."""

from datetime import datetime
from typing import Optional

from sqlalchemy import DateTime, Float, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..base import Base, utc_now


class Scan(Base):
    __tablename__ = "scans"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    # Pseudonymous ID only (e.g. ADNI RID) -- never names or other PHI
    subject_label: Mapped[Optional[str]] = mapped_column(String(64))
    file_path: Mapped[str] = mapped_column(String(512))          # relative to storage_dir
    sha256: Mapped[str] = mapped_column(String(64), index=True)  # duplicate detection
    n_rois: Mapped[int] = mapped_column(Integer)
    n_volumes: Mapped[int] = mapped_column(Integer)
    tr: Mapped[float] = mapped_column(Float)                     # seconds
    duration_s: Mapped[float] = mapped_column(Float)             # n_volumes * tr
    uploaded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    predictions: Mapped[list["Prediction"]] = relationship(
        back_populates="scan", cascade="all, delete-orphan", order_by="Prediction.id"
    )
