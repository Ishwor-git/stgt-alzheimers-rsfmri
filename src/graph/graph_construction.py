"""
Dynamic graph construction (Stage 1, part 3)
---------------------------------------------
Assembles timeseries.py and graph_computation.py into a subject's
SEQUENCE of PyG graphs -- the input to the Spatial GAT (Stage 2).

Each window becomes one torch_geometric.data.Data:
    x          : (N, window_volumes) z-scored BOLD segment per ROI
    edge_index : (2, E) symmetric top-k connectivity graph
    edge_attr  : (E,)   Pearson correlation of each edge

Entry points
    build_graph_sequence_from_scan  raw scan + its TR (recommended)
    build_dynamic_graph_sequence    series already on the target-TR grid,
                                    window/stride in volumes
"""

import numpy as np
import torch
from torch_geometric.data import Data

from .graph_computation import compute_connectivity, connectivity_to_edges, sliding_windows
from .timeseries import (
    DEFAULT_STRIDE_SECONDS,
    DEFAULT_TARGET_TR,
    DEFAULT_WINDOW_SECONDS,
    resample_to_tr,
    window_params,
    zscore_timeseries,
)


def build_dynamic_graph_sequence(
    roi_timeseries: np.ndarray,
    window_size: int = 30,
    stride: int = 5,
    top_k: int = 10,
    connectivity_method: str = "pearson",
    normalize: bool = True,
    use_abs: bool = True,
):
    """
    Builds one subject's graph sequence with window/stride in VOLUMES.
    The series must already be on the common TR grid.

    Parameters
    ----------
    roi_timeseries : (N, T) ROI-wise BOLD signal
    window_size, stride : sliding-window parameters in volumes
    top_k     : strongest neighbours kept per node
    normalize : z-score each ROI over the whole scan before windowing
    use_abs   : rank edges by |correlation|

    Returns
    -------
    graph_sequence : list[Data], one per window (length T')
    """
    ts = zscore_timeseries(roi_timeseries) if normalize else np.asarray(roi_timeseries)

    graph_sequence = []
    for window in sliding_windows(ts, window_size, stride):
        conn = compute_connectivity(window, method=connectivity_method)
        edge_index, edge_attr = connectivity_to_edges(conn, top_k=top_k, use_abs=use_abs)
        graph_sequence.append(Data(
            x=torch.tensor(window, dtype=torch.float32),
            edge_index=torch.from_numpy(edge_index),
            edge_attr=torch.from_numpy(edge_attr),
        ))
    return graph_sequence


def build_graph_sequence_from_scan(
    roi_timeseries: np.ndarray,
    tr: float,
    window_seconds: float = DEFAULT_WINDOW_SECONDS,
    stride_seconds: float = DEFAULT_STRIDE_SECONDS,
    target_tr: float = DEFAULT_TARGET_TR,
    top_k: int = 10,
    **kwargs,
):
    """
    Recommended entry point for real scans: resample to `target_tr`, then
    window by duration in seconds. Every subject therefore yields node
    features of identical length (window_seconds / target_tr volumes).
    Extra keyword arguments go to build_dynamic_graph_sequence.
    """
    ts = resample_to_tr(roi_timeseries, tr, target_tr)
    window_size, stride = window_params(window_seconds, stride_seconds, target_tr)
    return build_dynamic_graph_sequence(ts, window_size, stride, top_k, **kwargs)
