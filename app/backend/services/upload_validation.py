"""
Upload validation
------------------
Checks an uploaded preprocessed scan (npz bytes) before anything is stored.
SECURITY: uploads are parsed only with np.load(allow_pickle=False) -- never
torch.load / pickle -- after size and decompressed-size limits.
"""

import io
import zipfile

import numpy as np

from app.common.constants.upload import (
    MAX_TR_S,
    MAX_UNCOMPRESSED_MB,
    MAX_VOLUMES,
    MIN_TR_S,
    UPLOAD_EXTENSION,
)
from src.graph.timeseries import window_params
from stgt_common.constants.scan_file import NPZ_TIMESERIES_KEY, NPZ_TR_KEY

from .upload_error import UploadError

MB = 1024 * 1024


def check_container(data, filename, max_upload_mb):
    """Extension, size and zip limits -- before any parsing."""
    if not (filename or "").lower().endswith(UPLOAD_EXTENSION):
        raise UploadError(f"Expected a {UPLOAD_EXTENSION} file")
    if len(data) > max_upload_mb * MB:
        raise UploadError(f"File exceeds {max_upload_mb} MB", status_code=413)
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as zf:
            uncompressed = sum(info.file_size for info in zf.infolist())
    except zipfile.BadZipFile:
        raise UploadError("Not a valid .npz archive") from None
    if uncompressed > MAX_UNCOMPRESSED_MB * MB:
        raise UploadError(f"Decompressed content exceeds {MAX_UNCOMPRESSED_MB} MB", status_code=413)


def read_arrays(data):
    """(roi_timeseries, tr) from npz bytes; exactly the two expected keys, no pickles."""
    try:
        with np.load(io.BytesIO(data), allow_pickle=False) as npz:
            keys = set(npz.files)
            expected = {NPZ_TIMESERIES_KEY, NPZ_TR_KEY}
            if keys != expected:
                raise UploadError(f"npz must contain exactly {sorted(expected)}, found {sorted(keys)}")
            return npz[NPZ_TIMESERIES_KEY], npz[NPZ_TR_KEY]
    except UploadError:
        raise
    except Exception as exc:   # corrupt member, object array (pickle refused), ...
        raise UploadError(f"Could not read npz: {exc}") from None


def check_timeseries(ts, n_rois):
    if ts.ndim != 2 or not np.issubdtype(ts.dtype, np.floating):
        raise UploadError(f"'{NPZ_TIMESERIES_KEY}' must be a 2-D float array, got {ts.dtype} {ts.shape}")
    if ts.shape[0] != n_rois:
        raise UploadError(f"Expected {n_rois} ROIs (Schaefer-200 + Tian S1), got {ts.shape[0]}")
    if ts.shape[1] > MAX_VOLUMES:
        raise UploadError(f"{ts.shape[1]} volumes exceeds the limit of {MAX_VOLUMES}")
    if not np.isfinite(ts).all():
        raise UploadError("Time series contains NaN or infinite values")
    flat = np.flatnonzero(ts.std(axis=1) == 0)
    if flat.size:
        raise UploadError(f"ROIs constant over time (0-based ids): {flat[:10].tolist()}")


def check_tr(tr):
    if tr.size != 1 or not np.issubdtype(tr.dtype, np.number):
        raise UploadError(f"'{NPZ_TR_KEY}' must be a single number (seconds)")
    tr = float(tr.reshape(()))
    if not (np.isfinite(tr) and MIN_TR_S <= tr <= MAX_TR_S):
        raise UploadError(f"TR {tr} s outside the plausible range [{MIN_TR_S}, {MAX_TR_S}] s")
    return tr


def check_duration(n_volumes, tr, window_seconds, target_tr):
    """At least one window after resampling (same rule as resample_to_tr)."""
    window_size, _ = window_params(window_seconds, window_seconds, target_tr)
    if (n_volumes - 1) * tr < (window_size - 1) * target_tr:
        raise UploadError(f"Scan too short: {n_volumes} volumes at TR {tr} s "
                          f"is less than one {window_seconds:g} s window")


def validate_npz(data, filename, *, n_rois, window_seconds, target_tr, max_upload_mb):
    """Returns (roi_timeseries float64 (n_rois, T), tr seconds). Raises UploadError."""
    check_container(data, filename, max_upload_mb)
    ts, tr = read_arrays(data)
    check_timeseries(ts, n_rois)
    tr = check_tr(tr)
    check_duration(ts.shape[1], tr, window_seconds, target_tr)
    return ts.astype(np.float64), tr
