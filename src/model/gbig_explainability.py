"""
Stage 6: Graph-Based Integrated Gradients (GB-IG)
----------------------------------------------------
Implements the explainability layer described in Sections 3.3.4 and
4.3. Runs AFTER the model has produced a prediction (Stages 1-4) and
attributes that prediction back to:

    1. Individual ROIs (nodes)          -> ROI Importance Map (4.3.1)
    2. Individual functional connections (edges) -> Connectivity
       Importance Output (4.3.3)
    3. Individual time windows           -> Temporal Attention Output (4.3.2)

Integrated Gradients (Sundararajan et al., 2017) works by interpolating
between a "baseline" input (here: all-zero node features / edge
weights, representing "no signal") and the actual input, accumulating
gradients of the target class probability along that path. Because our
input is graph-structured (a SEQUENCE of graphs, not a single tensor),
this file adapts IG to interpolate node features and edge weights
independently at every time window while keeping graph connectivity
(edge_index) fixed -- hence "Graph-Based" Integrated Gradients.

Output of this stage feeds directly into the Clinical Report Output
(4.3.4) and Visualization Dashboard Output (4.3.5).
"""

import copy

import numpy as np
import torch
import torch.nn.functional as F
from torch_geometric.data import Data

from dynamic_graph_construction import build_dynamic_graph_sequence
from stgt_model_with_gcl import STGTModel


# ---------------------------------------------------------------------
# Placeholder ROI name lookup (replace with real Schaefer-200 labels)
# ---------------------------------------------------------------------
# In the real system this would be loaded from the atlas metadata
# stored in the Database Layer (Section 3.4.3). A handful of
# clinically well-known regions are named here for readability; all
# others fall back to a generic "ROI_<id>" label.
KNOWN_ROI_NAMES = {
    12: "Hippocampus",
    27: "Posterior Cingulate Cortex",
    45: "Precuneus",
    88: "Angular Gyrus",
    101: "Entorhinal Cortex",
}


def roi_name(idx: int) -> str:
    return KNOWN_ROI_NAMES.get(idx, f"ROI_{idx}")


# ---------------------------------------------------------------------
# 1. Build a zero baseline graph sequence matching the input's structure
# ---------------------------------------------------------------------
def make_baseline_sequence(graph_sequence):
    """
    Creates a 'no signal' baseline: same edge_index (graph topology)
    as the input, but node features and edge weights zeroed out. This
    is the standard IG baseline choice, representing the absence of
    any functional activity or connectivity.
    """
    baseline_sequence = []
    for snapshot in graph_sequence:
        baseline_sequence.append(
            Data(
                x=torch.zeros_like(snapshot.x),
                edge_index=snapshot.edge_index.clone(),
                edge_attr=torch.zeros_like(snapshot.edge_attr),
            )
        )
    return baseline_sequence


# ---------------------------------------------------------------------
# 2. Interpolate between baseline and input at a given alpha step
# ---------------------------------------------------------------------
def interpolate_sequence(graph_sequence, baseline_sequence, alpha: float):
    """
    Returns a new graph sequence where node features and edge weights
    are linearly interpolated: baseline + alpha * (input - baseline).
    edge_index (topology) is kept fixed -- only continuous quantities
    (features, weights) are interpolated, since graph structure itself
    is not differentiable.
    """
    interpolated = []
    for snap, base in zip(graph_sequence, baseline_sequence):
        x = base.x + alpha * (snap.x - base.x)
        edge_attr = base.edge_attr + alpha * (snap.edge_attr - base.edge_attr)
        x = x.clone().requires_grad_(True)
        edge_attr = edge_attr.clone().requires_grad_(True)
        interpolated.append(
            Data(x=x, edge_index=snap.edge_index, edge_attr=edge_attr)
        )
    return interpolated


# ---------------------------------------------------------------------
# 3. Core GB-IG routine
# ---------------------------------------------------------------------
def graph_integrated_gradients(
    model: STGTModel,
    graph_sequence,
    target_class: int = None,
    steps: int = 30,
):
    """
    Computes Integrated Gradients attribution for one subject's
    prediction, with respect to BOTH node features and edge weights,
    at every time window.

    Parameters
    ----------
    model         : trained STGTModel (in eval mode)
    graph_sequence: list[Data], the subject's Stage-1 dynamic graph sequence
    target_class  : int, index of class to explain (0=NC, 1=MCI, 2=AD).
                    If None, uses the model's own predicted class.
    steps         : number of interpolation steps (more = smoother/slower)

    Returns
    -------
    node_importance : np.ndarray, shape (T', N)
        Per-ROI, per-window importance score (sum of |IG| across the
        node's feature dimension).
    edge_importance  : list of np.ndarray, length T'
        Per-window edge importance scores, shape (E_t,) each -- E_t is
        that window's edge count (aligned with that window's edge_index).
    target_class     : int, the class actually explained
    """
    model.eval()

    baseline_sequence = make_baseline_sequence(graph_sequence)

    T_prime = len(graph_sequence)
    N = graph_sequence[0].x.shape[0]

    # Accumulators for gradients at each interpolation step
    node_grad_accum = [torch.zeros_like(s.x) for s in graph_sequence]
    edge_grad_accum = [torch.zeros_like(s.edge_attr) for s in graph_sequence]

    # First pass (alpha=1, i.e. the real input) to determine target class if needed
    if target_class is None:
        with torch.no_grad():
            probs, *_ = model(graph_sequence)
            target_class = torch.argmax(probs).item()

    # --- Riemann-sum approximation of the IG integral ---
    for step in range(1, steps + 1):
        alpha = step / steps
        interp_sequence = interpolate_sequence(graph_sequence, baseline_sequence, alpha)

        probs, z_G, window_weights, roi_weights = model(interp_sequence)
        target_prob = probs[target_class]

        model.zero_grad()
        # Gradients w.r.t. every window's x and edge_attr simultaneously
        grad_inputs = [s.x for s in interp_sequence] + [s.edge_attr for s in interp_sequence]
        grads = torch.autograd.grad(target_prob, grad_inputs, retain_graph=False, allow_unused=True)

        node_grads = grads[:T_prime]
        edge_grads = grads[T_prime:]

        for t in range(T_prime):
            if node_grads[t] is not None:
                node_grad_accum[t] += node_grads[t].detach()
            if edge_grads[t] is not None:
                edge_grad_accum[t] += edge_grads[t].detach()

    # --- Multiply averaged gradients by (input - baseline), per IG formula ---
    node_importance = np.zeros((T_prime, N))
    edge_importance = []

    for t in range(T_prime):
        avg_node_grad = node_grad_accum[t] / steps
        diff = graph_sequence[t].x - baseline_sequence[t].x
        ig_node = (avg_node_grad * diff)  # (N, window_size)
        node_importance[t] = ig_node.abs().sum(dim=1).numpy()  # sum over feature dim

        avg_edge_grad = edge_grad_accum[t] / steps
        edge_diff = graph_sequence[t].edge_attr - baseline_sequence[t].edge_attr
        ig_edge = (avg_edge_grad * edge_diff).abs().numpy()
        edge_importance.append(ig_edge)

    return node_importance, edge_importance, target_class


# ---------------------------------------------------------------------
# 4. Aggregate IG output into the clinical JSON formats (Section 4.3)
# ---------------------------------------------------------------------
def build_explainability_report(
    graph_sequence,
    node_importance: np.ndarray,
    edge_importance: list,
    prediction: dict,
    patient_id: str = "ADNI_001",
    top_k_rois: int = 3,
    top_k_windows: int = 2,
    top_k_edges: int = 2,
):
    """
    Converts raw GB-IG output into the structured JSON formats shown
    in Section 4.3 of the proposal: ROI Importance Map, Temporal
    Attention Output, Connectivity Importance Output, and a combined
    Clinical Report.
    """
    T_prime, N = node_importance.shape

    # --- 4.3.1 ROI Importance Map: aggregate each ROI's importance across all windows ---
    roi_scores = node_importance.sum(axis=0)  # (N,)
    roi_scores_norm = roi_scores / (roi_scores.max() + 1e-8)
    top_roi_idx = np.argsort(roi_scores_norm)[::-1][:top_k_rois]
    roi_importance_map = {
        "top_rois": [
            {"roi": roi_name(int(i)), "importance": round(float(roi_scores_norm[i]), 4)}
            for i in top_roi_idx
        ]
    }

    # --- 4.3.2 Temporal Attention Output: aggregate importance per window ---
    window_scores = node_importance.sum(axis=1)  # (T',)
    window_scores_norm = window_scores / (window_scores.max() + 1e-8)
    top_window_idx = np.argsort(window_scores_norm)[::-1][:top_k_windows]
    temporal_attention_output = {
        "important_time_windows": [
            {"window": int(w), "score": round(float(window_scores_norm[w]), 4)}
            for w in sorted(top_window_idx)
        ]
    }

    # --- 4.3.3 Connectivity Importance Output: strongest edges, aggregated over time ---
    # Aggregate edge importance across windows by (src, dst) pair.
    edge_score_map = {}
    for t, snapshot in enumerate(graph_sequence):
        edge_index = snapshot.edge_index.numpy()
        scores = edge_importance[t]
        for e in range(edge_index.shape[1]):
            src, dst = int(edge_index[0, e]), int(edge_index[1, e])
            key = (min(src, dst), max(src, dst))  # undirected aggregation
            edge_score_map[key] = edge_score_map.get(key, 0.0) + float(scores[e])

    sorted_edges = sorted(edge_score_map.items(), key=lambda kv: kv[1], reverse=True)
    max_edge_score = sorted_edges[0][1] if sorted_edges else 1.0
    top_edges = sorted_edges[:top_k_edges]
    connectivity_importance_output = {
        "top_connections": [
            {
                "roi1": roi_name(src),
                "roi2": roi_name(dst),
                "importance": round(score / (max_edge_score + 1e-8), 4),
            }
            for (src, dst), score in top_edges
        ]
    }

    # --- 4.3.4 Clinical Report Output: combined summary ---
    clinical_report = {
        "patient_id": patient_id,
        "diagnosis": prediction["prediction"],
        "confidence": prediction["confidence"][prediction["prediction"]],
        "important_roi": roi_importance_map["top_rois"][0]["roi"] if roi_importance_map["top_rois"] else None,
        "report_status": "Generated",
    }

    # --- 4.3.5 Visualization Dashboard Output: list of artifacts available ---
    visualization_dashboard_output = {
        "visualizations": [
            "Brain Connectivity Graph",
            "ROI Importance Heatmap",
            "Temporal Attention Plot",
            "Connectivity Matrix",
        ]
    }

    return {
        "roi_importance_map": roi_importance_map,
        "temporal_attention_output": temporal_attention_output,
        "connectivity_importance_output": connectivity_importance_output,
        "clinical_report": clinical_report,
        "visualization_dashboard_output": visualization_dashboard_output,
    }


# ---------------------------------------------------------------------
# 5. Self-test: full pipeline Stage 1 -> 4 -> GB-IG -> clinical report
# ---------------------------------------------------------------------
if __name__ == "__main__":
    import json

    torch.manual_seed(0)
    np.random.seed(0)

    N_ROIS = 200
    T_TIMEPOINTS = 140
    WINDOW_SIZE = 30
    STRIDE = 5
    D_MODEL = 32

    # --- Stage 1: build one subject's dynamic graph sequence ---
    synthetic_roi_ts = np.random.randn(N_ROIS, T_TIMEPOINTS)
    graph_sequence = build_dynamic_graph_sequence(
        synthetic_roi_ts, window_size=WINDOW_SIZE, stride=STRIDE, top_k=10,
    )

    # --- Stages 2-4: build model, get prediction ---
    model = STGTModel(window_size=WINDOW_SIZE, d_model=D_MODEL)
    model.eval()
    prediction = model.predict(graph_sequence)
    print("Model prediction:", prediction)

    # --- Stage 6: GB-IG attribution for the predicted class ---
    print("\nRunning Graph-Based Integrated Gradients (this may take a moment)...")
    node_importance, edge_importance, explained_class = graph_integrated_gradients(
        model, graph_sequence, target_class=None, steps=20,
    )
    print(f"Explained class: {STGTModel.CLASS_NAMES[explained_class]}")
    print(f"node_importance shape (T', N): {node_importance.shape}")
    print(f"edge_importance: list of {len(edge_importance)} windows, "
          f"first window shape: {edge_importance[0].shape}")

    # --- Build the full clinical explainability report (Section 4.3) ---
    report = build_explainability_report(
        graph_sequence, node_importance, edge_importance, prediction,
        patient_id="ADNI_001",
    )

    print("\n--- Full Explainability Report (Section 4.3 JSON formats) ---")
    print(json.dumps(report, indent=2))
