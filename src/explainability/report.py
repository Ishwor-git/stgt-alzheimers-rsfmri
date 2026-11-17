"""
Explanation report
-------------------
Turns a GBIGResult into the structured JSON consumed by the dashboard:
ROI importance, temporal importance, connectivity importance and a
summary. Every prediction and report carries the research-prototype
DISCLAIMER and never uses diagnostic wording (AGENTS.md guardrail).
"""

import numpy as np
import torch

from stgt_common.constants.classes import CLASS_NAMES
from stgt_common.constants.disclaimer import DISCLAIMER

from .atlas import RoiAtlas


def format_prediction(probs) -> dict:
    """One subject's (C,) probability vector -> readable dict with disclaimer."""
    probs = torch.as_tensor(probs).detach().cpu()
    idx = int(probs.argmax())
    return {
        "predicted_class": CLASS_NAMES[idx],
        "class_probabilities": {
            name: round(float(probs[i]), 4) for i, name in enumerate(CLASS_NAMES)
        },
        "disclaimer": DISCLAIMER,
    }


def _roi_entry(atlas, idx, score):
    info = atlas[idx]
    return {
        "roi_index": int(idx),
        "label": info.label,
        "hemisphere": info.hemisphere,
        "network": info.network_full_name,
        "importance": round(float(score), 4),
    }


def build_explanation_report(
    graph_sequence,
    result,
    probs,
    atlas=None,
    subject_id=None,
    top_k_rois: int = 5,
    top_k_windows: int = 3,
    top_k_edges: int = 5,
    window_seconds=None,
    stride_seconds=None,
):
    """
    Parameters
    ----------
    graph_sequence : list[Data] that was explained
    result         : GBIGResult from graph_integrated_gradients
    probs          : (C,) predicted class probabilities for this subject
    atlas          : RoiAtlas; None -> placeholder names (flagged in the report)
    subject_id     : identifier to show in the report (no default)
    window_seconds, stride_seconds : if given, windows also get start/end times

    Importances are normalised to [0, 1] by the maximum within each section.
    Edge importance sums both directions of each undirected pair over all windows.
    """
    T, N = result.node_importance.shape
    atlas = atlas if atlas is not None else RoiAtlas.placeholder(N)
    prediction = format_prediction(probs)

    # --- ROI importance (aggregated over windows) ---
    roi_scores = result.node_importance.sum(axis=0)
    roi_signed = result.node_ig.sum(axis=0)
    roi_norm = roi_scores / (roi_scores.max() + 1e-12)
    top_rois = []
    for i in np.argsort(roi_norm)[::-1][:top_k_rois]:
        entry = _roi_entry(atlas, i, roi_norm[i])
        entry["direction"] = "supports" if roi_signed[i] >= 0 else "opposes"
        top_rois.append(entry)

    # --- Temporal importance (aggregated over ROIs), listed chronologically ---
    win_scores = result.node_importance.sum(axis=1)
    win_norm = win_scores / (win_scores.max() + 1e-12)
    top_windows = []
    for w in sorted(np.argsort(win_norm)[::-1][:top_k_windows]):
        w = int(w)  # numpy int64 is not JSON-serialisable
        entry = {"window": w, "score": round(float(win_norm[w]), 4)}
        if window_seconds is not None and stride_seconds is not None:
            entry["start_s"] = round(w * stride_seconds, 1)
            entry["end_s"] = round(w * stride_seconds + window_seconds, 1)
        top_windows.append(entry)

    # --- Connectivity importance (undirected pairs, summed over windows) ---
    pair_scores = {}
    for t, snap in enumerate(graph_sequence):
        ei = snap.edge_index.cpu().numpy()
        for e, score in enumerate(result.edge_importance[t]):
            key = (int(min(ei[0, e], ei[1, e])), int(max(ei[0, e], ei[1, e])))
            pair_scores[key] = pair_scores.get(key, 0.0) + float(score)
    ranked = sorted(pair_scores.items(), key=lambda kv: kv[1], reverse=True)
    max_pair = ranked[0][1] if ranked else 1.0
    top_edges = [
        {
            "roi1": atlas[a].label,
            "roi2": atlas[b].label,
            "importance": round(s / (max_pair + 1e-12), 4),
        }
        for (a, b), s in ranked[:top_k_edges]
    ]

    return {
        "roi_importance": {"top_rois": top_rois},
        "temporal_importance": {"important_time_windows": top_windows},
        "connectivity_importance": {"top_connections": top_edges},
        "explanation_summary": {
            "subject_id": subject_id,
            **prediction,
            "explained_class": CLASS_NAMES[result.target_class],
            "explained_class_probability": round(result.f_input, 4),
            "completeness_error": round(result.completeness_error, 6),
            "atlas_labels": "placeholder" if atlas.is_placeholder else "atlas",
            "top_roi": top_rois[0]["label"] if top_rois else None,
        },
        "disclaimer": DISCLAIMER,
    }
