import math

from src.training.config import TrainConfig
from src.training.train import main


def test_synthetic_training_runs_end_to_end(tmp_path):
    cfg = TrainConfig(
        synthetic=True,
        n_synthetic_subjects=12,
        synthetic_visits=1,
        n_rois=60,                 # synthetic class blocks use ROIs 0-59
        window_seconds=30.0,       # 10 volumes at TR 3 s
        stride_seconds=15.0,
        top_k_edges=4,
        d_model=8,
        gat_hidden=8,
        gat_heads=2,
        transformer_heads=2,
        transformer_layers=1,
        transformer_ff=16,
        classifier_hidden=8,
        proj_dim=8,
        epochs=2,
        batch_size=4,
        device="cpu",
        split_path=str(tmp_path / "split.json"),
        checkpoint_path=str(tmp_path / "model.pt"),
        cache_dir=str(tmp_path / "cache"),
    )
    _, results = main(cfg)

    assert (tmp_path / "model.pt").exists()
    assert any((tmp_path / "cache").rglob("*.pt"))
    for part in ("val", "test"):
        assert math.isfinite(results[part]["loss"])
        assert sum(map(sum, results[part]["confusion_matrix"])) > 0
