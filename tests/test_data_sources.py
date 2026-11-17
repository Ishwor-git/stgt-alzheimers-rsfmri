import numpy as np
import pytest

from src.training.config import TrainConfig
from src.training.data_sources import load_manifest, load_scan
from src.training.scan_record import ScanRecord


def _write_scan(data_dir, scan_id, n_rois=216, tr=0.607):
    folder = data_dir / scan_id
    folder.mkdir(parents=True)
    arrays = {"roi_timeseries": np.zeros((n_rois, 50))}
    if tr is not None:
        arrays["tr"] = tr
    np.savez_compressed(folder / "roi_timeseries_filtered.npz", **arrays)


def test_manifest_with_and_without_tr(tmp_path):
    path = tmp_path / "manifest.csv"
    path.write_text("scan_id,rid,label,tr\nA_v0,A,CN,3.0\nB_v0,B,Dementia,\n")
    a, b = load_manifest(path)
    assert (a.label, a.tr) == (0, 3.0)
    assert (b.label, b.tr) == (2, None)


def test_npz_tr_is_used(tmp_path):
    _write_scan(tmp_path, "A_v0", tr=0.607)
    cfg = TrainConfig(data_dir=str(tmp_path))
    ts, tr = load_scan(ScanRecord("A_v0", "A", 0), cfg)
    assert ts.shape == (216, 50)
    assert tr == pytest.approx(0.607)


def test_manifest_tr_mismatch_raises(tmp_path):
    _write_scan(tmp_path, "A_v0", tr=0.607)
    cfg = TrainConfig(data_dir=str(tmp_path))
    with pytest.raises(ValueError, match="manifest TR"):
        load_scan(ScanRecord("A_v0", "A", 0, tr=3.0), cfg)


def test_missing_tr_everywhere_raises(tmp_path):
    _write_scan(tmp_path, "A_v0", tr=None)
    cfg = TrainConfig(data_dir=str(tmp_path))
    with pytest.raises(ValueError, match="no TR"):
        load_scan(ScanRecord("A_v0", "A", 0), cfg)


def test_wrong_roi_count_raises(tmp_path):
    _write_scan(tmp_path, "A_v0", n_rois=200)
    cfg = TrainConfig(data_dir=str(tmp_path))
    with pytest.raises(ValueError, match="216"):
        load_scan(ScanRecord("A_v0", "A", 0), cfg)
