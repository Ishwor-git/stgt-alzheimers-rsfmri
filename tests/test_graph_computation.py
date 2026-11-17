import warnings

import numpy as np
import pytest

from src.graph.graph_computation import (
    compute_connectivity,
    connectivity_to_edges,
    sliding_windows,
)


def test_sliding_windows_count_and_content():
    ts = np.arange(4 * 60, dtype=float).reshape(4, 60)
    windows = sliding_windows(ts, window_size=10, stride=5)
    assert len(windows) == 11
    assert windows[0].shape == (4, 10)
    assert np.array_equal(windows[1], ts[:, 5:15])


def test_sliding_windows_invalid_arguments():
    ts = np.zeros((4, 60))
    with pytest.raises(ValueError):
        sliding_windows(ts, window_size=10, stride=0)
    with pytest.raises(ValueError):
        sliding_windows(ts, window_size=61, stride=1)


def test_connectivity_properties():
    window = np.random.default_rng(0).standard_normal((6, 30))
    conn = compute_connectivity(window)
    assert np.all(np.diag(conn) == 0)
    assert np.all(np.abs(conn) <= 1 + 1e-12)
    np.testing.assert_allclose(conn, conn.T)


def test_constant_roi_gives_zero_row_without_warnings():
    window = np.random.default_rng(0).standard_normal((6, 30))
    window[0] = 1.0
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        conn = compute_connectivity(window)
    assert np.all(conn[0] == 0) and np.all(conn[:, 0] == 0)


@pytest.fixture
def conn():
    return compute_connectivity(np.random.default_rng(1).standard_normal((20, 30)))


def test_edges_symmetric_no_self_loops_min_degree(conn):
    edge_index, edge_attr = connectivity_to_edges(conn, top_k=4)
    pairs = set(zip(edge_index[0].tolist(), edge_index[1].tolist()))
    assert all((d, s) in pairs for s, d in pairs)
    assert all(s != d for s, d in pairs)
    assert np.all(np.bincount(edge_index[1], minlength=20) >= 4)
    np.testing.assert_allclose(edge_attr, conn[edge_index[0], edge_index[1]].astype(np.float32))


def test_each_node_receives_from_its_own_top_k(conn):
    edge_index, _ = connectivity_to_edges(conn, top_k=3, symmetric=False)
    for i in range(20):
        sources = set(edge_index[0][edge_index[1] == i].tolist())
        expected = set(np.argsort(-np.abs(conn[i]))[:3].tolist())
        assert sources == expected


def test_invalid_top_k(conn):
    with pytest.raises(ValueError):
        connectivity_to_edges(conn, top_k=0)
    with pytest.raises(ValueError):
        connectivity_to_edges(conn, top_k=20)
