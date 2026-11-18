"""Service status for the dashboard."""

from typing import Literal, Optional

from pydantic import BaseModel

from stgt_common.constants.disclaimer import DISCLAIMER

from .graph_settings_out import GraphSettingsOut


class HealthOut(BaseModel):
    status: Literal["ok", "degraded"]   # degraded = database unreachable
    database_ok: bool
    model_loaded: bool
    model_version: Optional[str]
    graph_settings: GraphSettingsOut
    disclaimer: str = DISCLAIMER
