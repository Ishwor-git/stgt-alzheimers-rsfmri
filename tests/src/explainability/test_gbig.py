import numpy as np

from tests.shared import N_ROIS
from src.explainability.gbig import graph_integrated_gradients


def test_completeness(tiny_model, make_seq):
    seq = make_seq(40, 3)
    res = graph_integrated_gradients(tiny_model, seq, steps=64, batch_steps=16)
    delta = res.f_input - res.f_baseline
    assert res.completeness_error <= 0.05 * abs(delta) + 1e-3


def test_output_shapes(tiny_model, make_seq):
    seq = make_seq(40, 3)  # 7 windows
    res = graph_integrated_gradients(tiny_model, seq, steps=8, batch_steps=4)
    assert res.node_ig.shape == (7, N_ROIS)
    assert res.node_importance.shape == (7, N_ROIS)
    assert np.all(res.node_importance >= 0)
    assert len(res.edge_ig) == len(res.edge_importance) == 7
    for t, s in enumerate(seq):
        assert res.edge_ig[t].shape == (s.edge_index.shape[1],)
    assert res.target_class in (0, 1, 2)


def test_explicit_target_class(tiny_model, make_seq):
    res = graph_integrated_gradients(tiny_model, make_seq(40, 3), target_class=2, steps=4)
    assert res.target_class == 2


def test_probabilities_match_forward_pass(tiny_model, make_seq):
    res = graph_integrated_gradients(tiny_model, make_seq(40, 4), steps=4)
    assert res.probabilities.shape == (3,)
    assert abs(res.probabilities.sum() - 1.0) < 1e-5
    assert abs(res.probabilities[res.target_class] - res.f_input) < 1e-6
    assert res.target_class == int(res.probabilities.argmax())
