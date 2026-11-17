"""One inference + GB-IG explanation job for a scan. Research output, not a diagnosis."""

from datetime import datetime
from typing import Optional

from sqlalchemy import JSON, CheckConstraint, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.common.constants.prediction_status import PREDICTION_STATUS_QUEUED, PREDICTION_STATUSES

from ..base import Base, utc_now

_ALLOWED = ", ".join(f"'{s}'" for s in PREDICTION_STATUSES)


class Prediction(Base):
    __tablename__ = "predictions"
    __table_args__ = (CheckConstraint(f"status IN ({_ALLOWED})", name="ck_prediction_status"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    scan_id: Mapped[int] = mapped_column(ForeignKey("scans.id", ondelete="CASCADE"), index=True)
    status: Mapped[str] = mapped_column(String(16), default=PREDICTION_STATUS_QUEUED)
    error: Mapped[Optional[str]] = mapped_column(Text)                   # set when failed

    # Filled when done
    probabilities: Mapped[Optional[dict]] = mapped_column(JSON)          # {"NC": p, "MCI": p, "AD": p}
    predicted_class: Mapped[Optional[str]] = mapped_column(String(8))
    explained_class: Mapped[Optional[str]] = mapped_column(String(8))    # GB-IG target class
    explanation: Mapped[Optional[dict]] = mapped_column(JSON)            # report + full importance arrays
    completeness_error: Mapped[Optional[float]] = mapped_column(Float)

    model_version: Mapped[str] = mapped_column(String(64))               # checkpoint sha256 prefix
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))

    scan: Mapped["Scan"] = relationship(back_populates="predictions")
    report: Mapped[Optional["Report"]] = relationship(
        back_populates="prediction", cascade="all, delete-orphan", uselist=False
    )
