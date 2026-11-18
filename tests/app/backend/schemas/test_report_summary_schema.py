"""ReportSummaryOut / GraphSettingsOut describe exactly what the backend produces."""

import numpy as np

from app.backend.schemas.graph_settings_out import GraphSettingsOut
from app.backend.schemas.report_summary.report_summary_out import ReportSummaryOut


def test_real_report_round_trips(tiny_service):
    ts = np.random.default_rng(0).standard_normal((216, 60))
    report = tiny_service.predict_and_explain(ts, 3.0)["explanation"]["report"]
    summary = ReportSummaryOut.model_validate(report)
    # Equal after a round trip: no field is dropped, renamed or retyped.
    assert summary.model_dump(mode="json") == report
    assert summary.roi_importance.top_rois[0].direction in ("supports", "opposes")


def test_graph_settings_round_trip(tiny_service):
    settings = GraphSettingsOut.model_validate(tiny_service.graph_settings)
    assert settings.model_dump() == tiny_service.graph_settings
