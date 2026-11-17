import json

import pytest
import torch
import torch.nn.functional as F

from stgt_common.constants.disclaimer import DISCLAIMER
from src.explainability.gbig import graph_integrated_gradients
from src.explainability.report import build_explanation_report, format_prediction


def _all_keys(obj):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield k
            yield from _all_keys(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from _all_keys(v)


def test_format_prediction():
    out = format_prediction(torch.tensor([0.2, 0.5, 0.3]))
    assert out["predicted_class"] == "MCI"
    assert out["disclaimer"] == DISCLAIMER


def test_report_guardrails_and_structure(tiny_model, make_seq):
    seq = make_seq(40, 3)
    res = graph_integrated_gradients(tiny_model, seq, steps=8, batch_steps=8)
    with torch.no_grad():
        probs = F.softmax(tiny_model(seq)[0], dim=-1)[0]
    with pytest.warns(UserWarning):  # no atlas -> placeholder names
        report = build_explanation_report(seq, res, probs, window_seconds=30, stride_seconds=15)

    json.dumps(report)  # must be JSON-serialisable for the dashboard
    assert not any("diagnos" in k.lower() for k in _all_keys(report))
    assert report["disclaimer"] == DISCLAIMER
    summary = report["explanation_summary"]
    assert summary["disclaimer"] == DISCLAIMER
    assert summary["atlas_labels"] == "placeholder"
    assert summary["subject_id"] is None
    for w in report["temporal_importance"]["important_time_windows"]:
        assert w["end_s"] - w["start_s"] == 30
    for r in report["roi_importance"]["top_rois"]:
        assert r["direction"] in ("supports", "opposes")
