"""
Time-series preparation (Stage 1, part 1)
------------------------------------------
Signal-level helpers applied to an ROI time series before any graph is
built.

    resample_to_tr      put every scan on a common TR grid
    zscore_timeseries   per-ROI normalisation
    seconds_to_volumes  duration -> number of volumes
    window_params       (window, stride) in seconds -> volumes

Reproducibility: ADNI mixes repetition times (ADNI-2 TR = 3 s, ADNI-3
multiband TR ~ 0.6 s). Windows are defined in SECONDS and every scan is
resampled to a common target TR (default 3 s), so the window length in
volumes -- also the GAT input size -- is identical for every subject.
Linear interpolation is adequate because the data is band-passed to
<= 0.1 Hz, below the Nyquist frequency of a 3 s grid (0.167 Hz).
"""

import numpy as np

DEFAULT_TARGET_TR = 3.0         # seconds
DEFAULT_WINDOW_SECONDS = 90.0   # 30 volumes at TR 3 s
DEFAULT_STRIDE_SECONDS = 15.0   # 5 volumes at TR 3 s


def resample_to_tr(roi_timeseries: np.ndarray, tr: float,
                   target_tr: float = DEFAULT_TARGET_TR) -> np.ndarray:
    """
    Resamples an (N, T) series acquired at `tr` seconds onto a `target_tr`
    grid by linear interpolation. Returns a new (N, T_new) array.
    """
    if tr <= 0 or target_tr <= 0:
        raise ValueError(f"TR values must be positive (tr={tr}, target_tr={target_tr})")
    ts = np.asarray(roi_timeseries, dtype=np.float64)
    if np.isclose(tr, target_tr):
        return ts.copy()

    n_rois, n_vols = ts.shape
    t_in = np.arange(n_vols) * tr
    n_out = int(np.floor(t_in[-1] / target_tr)) + 1
    t_out = np.arange(n_out) * target_tr
    out = np.empty((n_rois, n_out), dtype=np.float64)
    for i in range(n_rois):
        out[i] = np.interp(t_out, t_in, ts[i])
    return out


def zscore_timeseries(roi_timeseries: np.ndarray, eps: float = 1e-8) -> np.ndarray:
    """Per-ROI z-scoring over time. Constant (zero-variance) ROIs become all-zero."""
    ts = np.asarray(roi_timeseries, dtype=np.float64)
    mean = ts.mean(axis=1, keepdims=True)
    std = ts.std(axis=1, keepdims=True)
    return np.where(std > eps, (ts - mean) / np.maximum(std, eps), 0.0)


def seconds_to_volumes(seconds: float, tr: float) -> int:
    vols = int(round(seconds / tr))
    if vols < 1:
        raise ValueError(f"{seconds}s at TR={tr}s is less than one volume")
    return vols


def window_params(window_seconds: float = DEFAULT_WINDOW_SECONDS,
                  stride_seconds: float = DEFAULT_STRIDE_SECONDS,
                  target_tr: float = DEFAULT_TARGET_TR) -> tuple:
    """(window_size, stride) in volumes on the target-TR grid."""
    window_size = seconds_to_volumes(window_seconds, target_tr)
    stride = seconds_to_volumes(stride_seconds, target_tr)
    if window_size < 3:
        raise ValueError("A window must span at least 3 volumes for a correlation")
    return window_size, stride
