"""
Graph computation primitives (Stage 1, part 2)
-----------------------------------------------
Pure numerical functions that turn a prepared ROI time series into
connectivity graphs. No PyG objects are created here -- see
graph_construction.py for assembling graph sequences.

    sliding_windows       segment (N, T) into overlapping windows
    compute_connectivity  N x N Pearson FC for one window
    connectivity_to_edges FC matrix -> symmetric top-k edge list
"""

import numpy as np


def sliding_windows(roi_timeseries: np.ndarray, window_size: int, stride: int):
    """
    Splits an (N, T) series into windows of shape (N, window_size).
    Window w covers volumes [w * stride, w * stride + window_size).
    """
    _, T = roi_timeseries.shape
    if window_size > T:
        raise ValueError(f"window_size ({window_size}) cannot exceed T ({T})")
    if stride < 1:
        raise ValueError("stride must be >= 1")
    return [roi_timeseries[:, s:s + window_size]
            for s in range(0, T - window_size + 1, stride)]


def compute_connectivity(window: np.ndarray, method: str = "pearson") -> np.ndarray:
    """N x N connectivity matrix in [-1, 1] with a zeroed diagonal."""
    if method != "pearson":
        raise NotImplementedError(f"Connectivity method '{method}' not supported yet")
    # Constant ROIs give NaN correlations (replaced by 0 below); silence the
    # per-window RuntimeWarning.
    with np.errstate(invalid="ignore", divide="ignore"):
        conn = np.corrcoef(window)
    conn = np.nan_to_num(conn, nan=0.0)
    np.fill_diagonal(conn, 0.0)
    return conn


def connectivity_to_edges(conn: np.ndarray, top_k: int = 10,
                          use_abs: bool = True, symmetric: bool = True):
    """
    Keeps each node's top_k strongest connections.

    PyG passes messages edge_index[0] (source) -> edge_index[1] (target).
    Edges are built as neighbour -> node, so every node aggregates from its
    OWN top-k. With `symmetric=True` (default) the union of both directions
    is kept, giving an undirected graph (each node then has >= top_k edges).

    Parameters
    ----------
    conn      : (N, N) connectivity matrix
    top_k     : strongest neighbours kept per node
    use_abs   : rank by |correlation| (keeps strong anti-correlations)
    symmetric : keep edge (i, j) whenever either endpoint selected the other

    Returns
    -------
    edge_index : np.ndarray (2, E) int64
    edge_attr  : np.ndarray (E,)   float32, signed correlation per edge
    """
    N = conn.shape[0]
    if not 0 < top_k < N:
        raise ValueError(f"top_k must be in [1, {N - 1}], got {top_k}")

    ranking = (np.abs(conn) if use_abs else np.asarray(conn)).astype(np.float64, copy=True)
    np.fill_diagonal(ranking, -np.inf)  # never select self
    neighbours = np.argpartition(-ranking, top_k - 1, axis=1)[:, :top_k]  # (N, k)

    adj = np.zeros((N, N), dtype=bool)  # adj[target, source]
    adj[np.repeat(np.arange(N), top_k), neighbours.ravel()] = True
    if symmetric:
        adj |= adj.T
    np.fill_diagonal(adj, False)

    dst, src = np.nonzero(adj)
    edge_index = np.stack([src, dst]).astype(np.int64)
    edge_attr = conn[src, dst].astype(np.float32)
    return edge_index, edge_attr
