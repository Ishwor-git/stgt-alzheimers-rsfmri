"""
Data sources
-------------
Where scans and their ROI time series come from:

  * Real ADNI data: a manifest CSV (scan_id, rid, label, tr) built
    separately from ADNIMERGE, plus each scan's preprocessing output
    <data_dir>/<scan_id>/roi_timeseries_filtered.npz (key 'roi_timeseries').
  * Synthetic data (tests / smoke runs): balanced classes, several visits
    per participant, mixed TRs, and a weak planted class signal so a
    working pipeline should beat chance.
"""

import csv
import zlib
from pathlib import Path

import numpy as np

from ..common.constants import LABEL_MAP, NUM_CLASSES
from .scan_record import ScanRecord


def load_manifest(path) -> list:
    """CSV with columns scan_id, rid, label, tr. `label` may be a class index or an ADNI DX string."""
    records = []
    with open(path, newline="") as fh:
        for row in csv.DictReader(fh):
            raw = row["label"].strip()
            label = int(raw) if raw.isdigit() else LABEL_MAP[raw]
            records.append(ScanRecord(
                scan_id=row["scan_id"].strip(),
                rid=row["rid"].strip(),
                label=label,
                tr=float(row["tr"]),
            ))
    return records


def load_roi_timeseries(record, cfg) -> np.ndarray:
    """(N, T) band-passed ROI series for one scan."""
    if cfg.synthetic:
        return synthetic_roi_timeseries(record, cfg)
    path = Path(cfg.data_dir) / record.scan_id / "roi_timeseries_filtered.npz"
    ts = np.load(path)["roi_timeseries"]
    if ts.shape[0] != cfg.n_rois:
        raise ValueError(f"{path}: expected {cfg.n_rois} ROIs, found {ts.shape[0]}")
    return ts


def synthetic_records(cfg) -> list:
    """Balanced classes, several visits per participant, alternating TR 3 s / 0.607 s."""
    records = []
    for s in range(cfg.n_synthetic_subjects):
        rid = f"SYN{s:04d}"
        tr = 3.0 if s % 2 == 0 else 0.607
        for v in range(cfg.synthetic_visits):
            records.append(ScanRecord(f"{rid}_v{v}", rid, s % NUM_CLASSES, tr))
    return records


def synthetic_roi_timeseries(record, cfg) -> np.ndarray:
    """~420 s of noise plus a shared latent signal in a class-specific block of 20 ROIs."""
    # crc32 instead of hash(): Python randomises str hashes per process.
    rng = np.random.default_rng(zlib.crc32(record.scan_id.encode()))
    n_vols = int(round(420 / record.tr))
    ts = rng.standard_normal((cfg.n_rois, n_vols))
    block = slice(record.label * 20, record.label * 20 + 20)
    ts[block] += cfg.synthetic_signal * rng.standard_normal(n_vols)
    return ts
