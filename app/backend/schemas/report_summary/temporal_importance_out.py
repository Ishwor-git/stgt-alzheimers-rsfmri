"""Report section: temporal (window) importance, chronological."""

from pydantic import BaseModel

from .top_window_out import TopWindowOut


class TemporalImportanceOut(BaseModel):
    important_time_windows: list[TopWindowOut]
