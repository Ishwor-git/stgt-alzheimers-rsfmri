"""
Training configuration
-----------------------
All hyperparameters and paths for one training run. Window parameters are
in SECONDS (see src/graph/timeseries.py).
"""

from dataclasses import dataclass
from typing import Optional


@dataclass
class TrainConfig:
    # --- data ---
    data_dir: str = "data/ADNI_NIFTI"          # pipeline output: <scan_id>/roi_timeseries_filtered.npz
    manifest_path: str = "data/manifest.csv"   # columns: scan_id, rid, label[, tr]
    n_rois: int = 216                          # Schaefer-200 cortex + Tian S1 subcortex
    cortex_labels: Optional[str] = (
        "src/preprocessing/pipeline/resources/Schaefer2018_200Parcels_7Networks_order.txt")
    subcortex_labels: Optional[str] = (
        "src/preprocessing/pipeline/resources/Tian_Subcortex_S1_3T_label.txt")

    # --- graph construction ---
    window_seconds: float = 90.0
    stride_seconds: float = 15.0
    target_tr: float = 3.0
    top_k_edges: int = 10

    # --- model ---
    d_model: int = 32
    gat_hidden: int = 64
    gat_heads: int = 4
    transformer_heads: int = 4
    transformer_layers: int = 2
    transformer_ff: int = 128
    classifier_hidden: int = 64
    dropout: float = 0.2
    proj_dim: int = 32

    # --- optimisation ---
    lr: float = 1e-3
    weight_decay: float = 1e-4
    epochs: int = 50
    batch_size: int = 8
    class_weighted_loss: bool = True

    # --- contrastive (GCL) ---
    lambda_gcl: float = 0.5
    gcl_temperature: float = 0.5
    mask_prob: float = 0.2
    edge_drop_prob: float = 0.2

    # --- split / reproducibility ---
    val_frac: float = 0.15
    test_frac: float = 0.15
    seed: int = 0
    split_path: str = "outputs/split.json"     # reused unchanged for the ADMGCN benchmark

    # --- runtime ---
    device: str = "auto"                       # "auto" -> cuda if available
    checkpoint_path: str = "outputs/stgt_best_model.pt"
    resume_path: str = "outputs/train_resume.pt"   # written only when training stops early
    cache_dir: Optional[str] = "outputs/graph_cache"

    # --- synthetic data (tests / smoke runs only) ---
    synthetic: bool = False
    n_synthetic_subjects: int = 24
    synthetic_visits: int = 2
    synthetic_signal: float = 0.8              # strength of the planted class signal
