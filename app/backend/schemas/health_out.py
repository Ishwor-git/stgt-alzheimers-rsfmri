"""Service status for the dashboard."""

from typing import Optional

from pydantic import BaseModel

from stgt_common.constants.disclaimer import DISCLAIMER


class HealthOut(BaseModel):
    status: str                    # "ok" | "degraded" (database unreachable)
    database_ok: bool
    model_loaded: bool
    model_version: Optional[str]
    graph_settings: dict           # n_rois, window/stride seconds, target TR, top-k
    disclaimer: str = DISCLAIMER
