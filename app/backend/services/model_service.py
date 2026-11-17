"""
Model service
--------------
The loaded checkpoint plus everything needed to run it on one scan:
graph settings from the checkpoint, the ROI atlas, and GB-IG options.
One instance per app; predictions run one at a time (GB-IG memory).
"""

import hashlib
import threading

from src.explainability.gbig import graph_integrated_gradients
from src.explainability.importance_maps import importance_maps
from src.explainability.report import build_explanation_report, format_prediction
from src.graph.graph_construction import build_graph_sequence_from_scan
from src.graph.timeseries import window_params
from src.inference.checkpoint import graph_settings, load_checkpoint
from src.training.train import resolve_device
from stgt_common.constants.classes import CLASS_NAMES

from .atlas_seed import load_roi_atlas


def file_version(path, length=12):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()[:length]


class ModelService:
    def __init__(self, checkpoint_path, resources_dir, device="auto", gbig_steps=32, gbig_batch_steps=8):
        self.device = resolve_device(device)
        self.model, config, window_size = load_checkpoint(checkpoint_path, self.device)
        self.version = file_version(checkpoint_path)
        self.graph_settings = graph_settings(config)
        self.atlas = load_roi_atlas(resources_dir)
        self.gbig_steps, self.gbig_batch_steps = gbig_steps, gbig_batch_steps
        self._lock = threading.Lock()

        g = self.graph_settings
        if len(self.atlas) != g["n_rois"]:
            raise ValueError(f"Atlas has {len(self.atlas)} ROIs, checkpoint expects {g['n_rois']}")
        expected, _ = window_params(g["window_seconds"], g["stride_seconds"], g["target_tr"])
        if expected != window_size:
            raise ValueError(f"Checkpoint window_size {window_size} != {expected} from its graph settings")

    def predict_and_explain(self, ts, tr):
        """(n_rois, T) series at `tr` s -> JSON-safe prediction + explanation."""
        g = self.graph_settings
        seq = build_graph_sequence_from_scan(ts, tr, g["window_seconds"], g["stride_seconds"],
                                             g["target_tr"], g["top_k_edges"])
        with self._lock:
            result = graph_integrated_gradients(self.model, seq, steps=self.gbig_steps,
                                                batch_steps=self.gbig_batch_steps)
        report = build_explanation_report(seq, result, result.probabilities, atlas=self.atlas,
                                          top_k_rois=10, top_k_windows=3, top_k_edges=10,
                                          window_seconds=g["window_seconds"],
                                          stride_seconds=g["stride_seconds"])
        return {
            "prediction": format_prediction(result.probabilities),
            "explained_class": CLASS_NAMES[result.target_class],
            "completeness_error": float(result.completeness_error),
            "explanation": {"report": report, "maps": importance_maps(result),
                            "n_windows": len(seq), "graph_settings": dict(g)},
        }
