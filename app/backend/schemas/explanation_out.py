"""Full-resolution GB-IG importances for the dashboard (finished predictions only)."""

from pydantic import BaseModel

from stgt_common.constants.disclaimer import DISCLAIMER


class ExplanationOut(BaseModel):
    prediction_id: int
    explained_class: str
    n_windows: int
    window_seconds: float
    stride_seconds: float
    window_start_s: list[float]                  # (n_windows,)
    roi_importance: list[float]                  # (n_rois,)  [0, 1]
    roi_direction: list[float]                   # (n_rois,)  [-1, 1], + supports explained class
    window_importance: list[float]               # (n_windows,) [0, 1]
    roi_window_importance: list[list[float]]     # (n_rois, n_windows) [0, 1]
    disclaimer: str = DISCLAIMER

    @classmethod
    def from_row(cls, pred):
        exp = pred.explanation
        g, maps, n = exp["graph_settings"], exp["maps"], exp["n_windows"]
        return cls(
            prediction_id=pred.id, explained_class=pred.explained_class, n_windows=n,
            window_seconds=g["window_seconds"], stride_seconds=g["stride_seconds"],
            window_start_s=[round(w * g["stride_seconds"], 1) for w in range(n)],
            **maps,
        )
