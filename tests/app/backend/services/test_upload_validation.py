"""validate_npz: container limits, key set, content and duration checks."""

import io

import numpy as np
import pytest

from app.backend.services import upload_validation
from app.backend.services.upload_error import UploadError
from app.backend.services.upload_validation import validate_npz

N_ROIS = 216
LIMITS = dict(n_rois=N_ROIS, window_seconds=90.0, target_tr=3.0, max_upload_mb=50)


def npz_bytes(compressed=False, **arrays):
    buf = io.BytesIO()
    (np.savez_compressed if compressed else np.savez)(buf, **arrays)
    return buf.getvalue()


def scan(n_vols=140, tr=3.0, n_rois=N_ROIS, seed=0):
    rng = np.random.default_rng(seed)
    return npz_bytes(roi_timeseries=rng.standard_normal((n_rois, n_vols)), tr=np.float64(tr))


def assert_rejected(data, match, status=422, filename="scan.npz", **limits):
    with pytest.raises(UploadError, match=match) as exc:
        validate_npz(data, filename, **{**LIMITS, **limits})
    assert exc.value.status_code == status


@pytest.mark.parametrize("tr, n_vols", [(3.0, 140), (0.607, 700)])
def test_valid_scan_passes(tr, n_vols):
    ts, got_tr = validate_npz(scan(n_vols, tr), "sub.NPZ", **LIMITS)
    assert ts.dtype == np.float64 and ts.shape == (N_ROIS, n_vols)
    assert got_tr == pytest.approx(tr)


# --- container -------------------------------------------------------------

def test_wrong_extension():
    assert_rejected(scan(), "Expected a .npz", filename="scan.npy")


def test_over_size_cap():
    assert_rejected(scan(), "exceeds 0 MB", status=413, max_upload_mb=0)


def test_not_a_zip():
    assert_rejected(b"not a zip at all", "Not a valid .npz")


def test_decompression_bomb(monkeypatch):
    monkeypatch.setattr(upload_validation, "MAX_UNCOMPRESSED_MB", 1)
    data = npz_bytes(compressed=True, roi_timeseries=np.zeros((N_ROIS, 1000)), tr=np.float64(3.0))
    assert len(data) < 1024 * 1024
    assert_rejected(data, "Decompressed content", status=413)


# --- key set ---------------------------------------------------------------

def test_missing_tr():
    assert_rejected(npz_bytes(roi_timeseries=np.ones((N_ROIS, 140))), "exactly")


def test_extra_key():
    data = npz_bytes(roi_timeseries=np.ones((N_ROIS, 140)), tr=np.float64(3.0), notes=np.array(["x"]))
    assert_rejected(data, "exactly")


def test_object_array_refused():
    data = npz_bytes(roi_timeseries=np.array([{"a": 1}], dtype=object), tr=np.float64(3.0))
    assert_rejected(data, "Could not read npz")


# --- content ---------------------------------------------------------------

@pytest.mark.parametrize("ts, match", [
    (np.random.default_rng(0).standard_normal((200, 140)), "Expected 216 ROIs"),
    (np.random.default_rng(0).standard_normal((N_ROIS, 140, 1)), "2-D float"),
    (np.arange(N_ROIS * 140).reshape(N_ROIS, 140), "2-D float"),
    (np.random.default_rng(0).standard_normal((N_ROIS, 4001)), "exceeds the limit"),
])
def test_bad_timeseries(ts, match):
    assert_rejected(npz_bytes(roi_timeseries=ts, tr=np.float64(3.0)), match)


def test_nan_rejected():
    ts = np.random.default_rng(0).standard_normal((N_ROIS, 140))
    ts[5, 7] = np.nan
    assert_rejected(npz_bytes(roi_timeseries=ts, tr=np.float64(3.0)), "NaN")


def test_constant_roi_rejected():
    ts = np.random.default_rng(0).standard_normal((N_ROIS, 140))
    ts[42] = 1.0
    assert_rejected(npz_bytes(roi_timeseries=ts, tr=np.float64(3.0)), r"constant over time.*\[42\]")


@pytest.mark.parametrize("tr, match", [
    (np.float64(0.0), "outside the plausible range"),
    (np.float64(20.0), "outside the plausible range"),
    (np.float64(np.nan), "outside the plausible range"),
    (np.array([3.0, 3.0]), "single number"),
    (np.array("3.0"), "single number"),
])
def test_bad_tr(tr, match):
    ts = np.random.default_rng(0).standard_normal((N_ROIS, 140))
    assert_rejected(npz_bytes(roi_timeseries=ts, tr=tr), match)


# --- duration --------------------------------------------------------------

def test_exactly_one_window_passes_and_one_less_fails():
    # 90 s window at target TR 3 s = 30 volumes
    validate_npz(scan(n_vols=30, tr=3.0), "s.npz", **LIMITS)
    assert_rejected(scan(n_vols=29, tr=3.0), "too short")
