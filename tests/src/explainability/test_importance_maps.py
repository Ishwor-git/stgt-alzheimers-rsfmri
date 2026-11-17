"""importance_maps: full-resolution arrays for the dashboard."""

import json

import numpy as np

from src.explainability.gbig import graph_integrated_gradients
from src.explainability.importance_maps import importance_maps
from tests.shared import N_ROIS


def test_shapes_ranges_and_json(tiny_model, make_seq):
    seq = make_seq(60, 0)
    res = graph_integrated_gradients(tiny_model, seq, steps=4)
    maps = importance_maps(res)
    T = len(seq)

    assert len(maps["roi_importance"]) == N_ROIS
    assert len(maps["roi_direction"]) == N_ROIS
    assert len(maps["window_importance"]) == T
    assert np.array(maps["roi_window_importance"]).shape == (N_ROIS, T)

    for key in ("roi_importance", "window_importance", "roi_window_importance"):
        a = np.array(maps[key])
        assert a.min() >= 0 and abs(a.max() - 1) < 1e-3

    d = np.array(maps["roi_direction"])
    assert np.abs(d).max() <= 1.0 + 1e-9
    assert (np.sign(d) == np.sign(np.round(res.node_ig.sum(axis=0) / np.abs(res.node_ig.sum(axis=0)).max(), 4))).all()
    json.dumps(maps)
