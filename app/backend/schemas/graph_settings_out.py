"""Graph-construction settings in use (from the checkpoint, or TrainConfig defaults)."""

from pydantic import BaseModel


class GraphSettingsOut(BaseModel):
    n_rois: int
    window_seconds: float
    stride_seconds: float
    target_tr: float                # scans are resampled to this TR (s)
    top_k_edges: int
