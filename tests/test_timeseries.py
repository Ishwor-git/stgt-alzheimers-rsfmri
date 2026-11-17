import numpy as np
import pytest

from src.graph.timeseries import (
    resample_to_tr,
    seconds_to_volumes,
    window_params,
    zscore_timeseries,
)


def test_resample_same_tr_returns_copy():
    ts = np.random.default_rng(0).standard_normal((5, 50))
    out = resample_to_tr(ts, 3.0, 3.0)
    assert np.array_equal(out, ts)
    assert out is not ts


def test_resample_length_covers_scan_duration():
    out = resample_to_tr(np.zeros((3, 976)), tr=0.607, target_tr=3.0)
    expected = int(np.floor(975 * 0.607 / 3.0)) + 1
    assert out.shape == (3, expected)


def test_resample_preserves_slow_signal():
    tr = 0.5
    t_in = np.arange(600) * tr
    sig = np.sin(2 * np.pi * 0.05 * t_in)[None, :]
    out = resample_to_tr(sig, tr, 3.0)
    t_out = np.arange(out.shape[1]) * 3.0
    np.testing.assert_allclose(out[0], np.sin(2 * np.pi * 0.05 * t_out), atol=1e-6)


def test_resample_rejects_invalid_tr():
    with pytest.raises(ValueError):
        resample_to_tr(np.zeros((2, 10)), tr=0.0)


def test_zscore_mean_zero_std_one_and_constant_rows_zero():
    ts = 5 + 3 * np.random.default_rng(1).standard_normal((4, 100))
    ts[2] = 7.0  # constant ROI
    z = zscore_timeseries(ts)
    keep = [0, 1, 3]
    np.testing.assert_allclose(z[keep].mean(axis=1), 0.0, atol=1e-10)
    np.testing.assert_allclose(z[keep].std(axis=1), 1.0, atol=1e-10)
    assert np.all(z[2] == 0.0)


def test_seconds_to_volumes():
    assert seconds_to_volumes(90, 3.0) == 30
    with pytest.raises(ValueError):
        seconds_to_volumes(0.1, 3.0)


def test_window_params_defaults_and_minimum():
    assert window_params() == (30, 5)
    with pytest.raises(ValueError):
        window_params(window_seconds=6, stride_seconds=3, target_tr=3.0)  # 2 volumes
