import numpy as np
import torch

from src.graph.graph_construction import (
    build_dynamic_graph_sequence,
    build_graph_sequence_from_scan,
)
from src.graph.timeseries import zscore_timeseries


def test_sequence_shapes_and_dtypes():
    ts = np.random.default_rng(0).standard_normal((20, 60))
    seq = build_dynamic_graph_sequence(ts, window_size=10, stride=5, top_k=4)
    assert len(seq) == 11
    g = seq[0]
    assert g.x.shape == (20, 10) and g.x.dtype == torch.float32
    assert g.edge_index.dtype == torch.long and g.edge_index.shape[0] == 2
    assert g.edge_attr.shape == (g.edge_index.shape[1],)


def test_node_features_are_zscored_over_whole_scan():
    ts = 5 + 3 * np.random.default_rng(1).standard_normal((20, 60))
    seq = build_dynamic_graph_sequence(ts, window_size=10, stride=5, top_k=4)
    expected = zscore_timeseries(ts)[:, :10].astype(np.float32)
    np.testing.assert_allclose(seq[0].x.numpy(), expected, rtol=1e-6)


def test_mixed_tr_scans_give_same_feature_length():
    rng = np.random.default_rng(2)
    adni2 = build_graph_sequence_from_scan(rng.standard_normal((20, 140)), tr=3.0, top_k=4)
    adni3 = build_graph_sequence_from_scan(rng.standard_normal((20, 976)), tr=0.607, top_k=4)
    assert adni2[0].x.shape[1] == adni3[0].x.shape[1] == 30
    assert len(adni2) == 23
