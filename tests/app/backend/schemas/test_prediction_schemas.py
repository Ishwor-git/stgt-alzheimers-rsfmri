"""PredictionOut / ExplanationOut built from Prediction rows."""

from datetime import datetime, timezone

from app.backend.db.models import Prediction
from app.backend.schemas.explanation_out import ExplanationOut
from app.backend.schemas.prediction_out import PredictionOut
from stgt_common.constants.disclaimer import DISCLAIMER

NOW = datetime(2026, 11, 17, 12, 0)


def _done_row(n_rois=4, n_windows=3):
    return Prediction(
        id=7, scan_id=1, status="done", model_version="abc", created_at=NOW,
        started_at=NOW, finished_at=NOW,
        probabilities={"NC": 0.2, "MCI": 0.5, "AD": 0.3}, predicted_class="MCI",
        explained_class="MCI", completeness_error=0.001,
        explanation={
            "report": {"roi_importance": {"top_rois": []}},
            "n_windows": n_windows,
            "graph_settings": {"window_seconds": 90.0, "stride_seconds": 15.0},
            "maps": {
                "roi_importance": [0.5] * n_rois, "roi_direction": [0.1] * n_rois,
                "window_importance": [1.0] * n_windows,
                "roi_window_importance": [[0.2] * n_windows for _ in range(n_rois)],
            },
        },
    )


def test_queued_row_has_null_results_and_disclaimer():
    out = PredictionOut.from_row(Prediction(id=1, scan_id=1, status="queued",
                                            model_version="abc", created_at=NOW))
    assert out.class_probabilities is None and out.report_summary is None
    assert out.disclaimer == DISCLAIMER
    assert out.model_dump(mode="json")["created_at"].endswith(("Z", "+00:00"))


def test_done_row():
    out = PredictionOut.from_row(_done_row())
    assert out.class_probabilities["MCI"] == 0.5
    assert out.report_summary == {"roi_importance": {"top_rois": []}}
    assert datetime.fromisoformat(out.model_dump(mode="json")["finished_at"]).tzinfo == timezone.utc


def test_explanation_out():
    out = ExplanationOut.from_row(_done_row(n_rois=4, n_windows=3))
    assert out.window_start_s == [0.0, 15.0, 30.0]
    assert len(out.roi_importance) == 4 and len(out.window_importance) == 3
    assert len(out.roi_window_importance) == 4 and len(out.roi_window_importance[0]) == 3
    assert out.disclaimer == DISCLAIMER
