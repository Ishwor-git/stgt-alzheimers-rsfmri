"""
Stage 1: Dynamic Graph Construction
------------------------------------
Converts a subject's ROI-wise BOLD time series (shape N x T, from the
preprocessing pipeline: slice-time correction -> motion correction ->
normalization -> smoothing -> Schaefer parcellation -> ROI extraction)
into a SEQUENCE of dynamic functional connectivity graphs using a
sliding-window approach.

Output of this stage: a list of torch_geometric.data.Data objects,
one per time window, each holding:
    - x          : node features (windowed ROI time series segment)
    - edge_index : graph connectivity (which ROI pairs are connected)
    - edge_attr  : edge weights (functional connectivity strength)

This sequence is what feeds Stage 2 (Graph Attention Network).
"""

import numpy as np
import torch
from torch_geometric.data import Data


# ---------------------------------------------------------------------
# 1. Sliding window segmentation
# ---------------------------------------------------------------------
def sliding_windows(roi_timeseries: np.ndarray, window_size: int, stride: int):
    """
    Splits an ROI time series into overlapping windows.

    Parameters
    ----------
    roi_timeseries : np.ndarray, shape (N, T)
        N = number of ROIs (e.g. 200 for Schaefer-200)
        T = number of fMRI time points (volumes)
    window_size : int
        Number of time points per window (e.g. 30 volumes)
    stride : int
        Step size between consecutive windows (e.g. 5 -> heavy overlap)

    Returns
    -------
    windows : list of np.ndarray, each of shape (N, window_size)
    """
    N, T = roi_timeseries.shape
    if window_size > T:
        raise ValueError(f"window_size ({window_size}) cannot exceed T ({T})")

    windows = []
    start = 0
    while start + window_size <= T:
        windows.append(roi_timeseries[:, start:start + window_size])
        start += stride
    return windows


# ---------------------------------------------------------------------
# 2. Functional connectivity per window
# ---------------------------------------------------------------------
def compute_connectivity(window: np.ndarray, method: str = "pearson") -> np.ndarray:
    """
    Computes an N x N functional connectivity matrix for one window.

    Parameters
    ----------
    window : np.ndarray, shape (N, window_size)
    method : str
        "pearson" -> Pearson correlation between ROI time series

    Returns
    -------
    conn : np.ndarray, shape (N, N), values in [-1, 1], diagonal zeroed
    """
    if method == "pearson":
        conn = np.corrcoef(window)  # (N, N)
        conn = np.nan_to_num(conn, nan=0.0)
        np.fill_diagonal(conn, 0.0)
        return conn
    else:
        raise NotImplementedError(f"Connectivity method '{method}' not supported yet")


# ---------------------------------------------------------------------
# 3. Sparsify connectivity into a graph (top-k or threshold)
# ---------------------------------------------------------------------
def connectivity_to_edges(conn: np.ndarray, top_k: int = 10, use_abs: bool = True):
    """
    Converts a dense N x N connectivity matrix into a sparse edge list,
    keeping only the top_k strongest connections per node. This keeps
    the graph computationally tractable and forces the model to focus
    on the most diagnostically relevant connections (refined further
    by GAT's learned attention in Stage 2).

    Parameters
    ----------
    conn : np.ndarray, shape (N, N)
    top_k : int
        Number of strongest neighbors to keep per node
    use_abs : bool
        If True, rank edges by absolute correlation strength
        (keeps strong negative/anti-correlated connections too)

    Returns
    -------
    edge_index : np.ndarray, shape (2, num_edges)
    edge_attr  : np.ndarray, shape (num_edges,)
    """
    N = conn.shape[0]
    ranking = np.abs(conn) if use_abs else conn

    src_list, dst_list, weight_list = [], [], []
    for i in range(N):
        neighbor_scores = ranking[i]
        top_neighbors = np.argsort(neighbor_scores)[::-1][:top_k]
        for j in top_neighbors:
            if j == i:
                continue
            src_list.append(i)
            dst_list.append(j)
            weight_list.append(conn[i, j])

    edge_index = np.array([src_list, dst_list], dtype=np.int64)
    edge_attr = np.array(weight_list, dtype=np.float32)
    return edge_index, edge_attr


# ---------------------------------------------------------------------
# 4. Full pipeline: ROI time series -> sequence of PyG graphs
# ---------------------------------------------------------------------
def build_dynamic_graph_sequence(
    roi_timeseries: np.ndarray,
    window_size: int = 30,
    stride: int = 5,
    top_k: int = 10,
    connectivity_method: str = "pearson",
):
    """
    Full Stage-1 pipeline for a single subject.

    Parameters
    ----------
    roi_timeseries : np.ndarray, shape (N, T)
        Output of the preprocessing pipeline (Section 3.2).
    window_size, stride : sliding window parameters
    top_k : edges kept per node when sparsifying each window's graph
    connectivity_method : passed to compute_connectivity()

    Returns
    -------
    graph_sequence : list[torch_geometric.data.Data]
        Length T' (number of windows). Each Data object represents
        one dynamic connectivity snapshot Gt, ready to be batched
        and fed into the Spatial GAT (Stage 2).
    """
    windows = sliding_windows(roi_timeseries, window_size, stride)

    graph_sequence = []
    for window in windows:
        conn = compute_connectivity(window, method=connectivity_method)
        edge_index, edge_attr = connectivity_to_edges(conn, top_k=top_k)

        # Node features: the raw BOLD signal segment for this window.
        # Shape (N, window_size) -> each ROI's own time series is its
        # feature vector for this snapshot.
        node_features = torch.tensor(window, dtype=torch.float32)

        data = Data(
            x=node_features,
            edge_index=torch.tensor(edge_index, dtype=torch.long),
            edge_attr=torch.tensor(edge_attr, dtype=torch.float32),
        )
        graph_sequence.append(data)

    return graph_sequence


# ---------------------------------------------------------------------
# 5. Quick self-test with synthetic data (stand-in for real ADNI input)
# ---------------------------------------------------------------------
if __name__ == "__main__":
    np.random.seed(0)

    N_ROIS = 200        # Schaefer-200 atlas
    T_TIMEPOINTS = 140  # typical rs-fMRI scan length

    # Simulated ROI time series -- replace with real output of
    # Section 3.2 preprocessing pipeline (nilearn / DPARSF / SPM12 extraction)
    synthetic_roi_ts = np.random.randn(N_ROIS, T_TIMEPOINTS)

    graph_sequence = build_dynamic_graph_sequence(
        synthetic_roi_ts,
        window_size=30,
        stride=5,
        top_k=10,
    )

    print(f"Number of ROIs: {N_ROIS}")
    print(f"Number of time points: {T_TIMEPOINTS}")
    print(f"Number of graph snapshots (T'): {len(graph_sequence)}")
    print("\nFirst graph snapshot:")
    print(graph_sequence[0])
    print(f"  node feature shape : {graph_sequence[0].x.shape}")
    print(f"  edge_index shape   : {graph_sequence[0].edge_index.shape}")
    print(f"  edge_attr shape    : {graph_sequence[0].edge_attr.shape}")
