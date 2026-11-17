"""
Full-resolution importance arrays for visualisation (the report keeps only
top-k). Magnitudes are normalised to [0, 1] by their maximum; direction to
[-1, 1] (+ supports the explained class, - opposes it).
"""

import numpy as np

EPS = 1e-12


def _unit(a):
    return a / (np.abs(a).max() + EPS)


def importance_maps(result):
    node_imp = result.node_importance          # (T', N)
    roi_signed = result.node_ig.sum(axis=0)    # (N,)
    return {
        "roi_importance": np.round(_unit(node_imp.sum(axis=0)), 4).tolist(),     # (N,)
        "roi_direction": np.round(_unit(roi_signed), 4).tolist(),                # (N,)
        "window_importance": np.round(_unit(node_imp.sum(axis=1)), 4).tolist(),  # (T',)
        "roi_window_importance": np.round(_unit(node_imp.T), 4).tolist(),        # (N, T')
    }
