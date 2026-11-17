"""
Data sources
-------------
Where scans and their ROI time series come from:

  * Real ADNI data: a manifest CSV (scan_id, rid, label[, tr]) built
    separately from ADNIMERGE, plus each scan's preprocessing output
    <data_dir>/<scan_id>/roi_timeseries_filtered.npz with keys
    'roi_timeseries' (N x T) and 'tr' (seconds, from the DICOM headers).
    The npz TR is authoritative; a manifest TR, if given, must agree.
  * Synthetic data (tests / smoke runs): balanced classes, several visits
    per participant, mixed TRs, and a weak planted class signal so a
    working pipeline should beat chance.
"""

import csv
import zlib
from pathlib import Path

import numpy as np

from stgt_common.constants.classes import NUM_CLASSES
from stgt_common.constants.scan_file import NPZ_TIMESERIES_KEY, NPZ_TR_KEY, SCAN_FILENAME

from ..common.constants.diagnosis_labels import LABEL_MAP
from .scan_record import ScanRecord


def load_manifest(path) -> list:
    """
    CSV with columns scan_id, rid, label and optionally tr.
    `label` may be a class index or an ADNI DX string.
    """
    records = []
    with open(path, newline="") as fh:
        for row in csv.DictReader(fh):
            raw = row["label"].strip()
            label = int(raw) if raw.isdigit() else LABEL_MAP[raw]
            tr_raw = (row.get("tr") or "").strip()
            records.append(ScanRecord(
                scan_id=row["scan_id"].strip(),
                rid=row["rid"].strip(),
                label=label,
                tr=float(tr_raw) if tr_raw else None,
            ))
    return records


def load_scan(record, cfg):
    """
    Returns (roi_timeseries (N, T), tr in seconds) for one scan.
    For real data the TR stored in the npz is used; a manifest TR that
    disagrees by more than 10 ms raises an error.
    """
    if cfg.synthetic:
        return synthetic_roi_timeseries(record, cfg), record.tr

    path = Path(cfg.data_dir) / record.scan_id / SCAN_FILENAME
    with np.load(path) as npz:
        ts = npz[NPZ_TIMESERIES_KEY]
        npz_tr = float(npz[NPZ_TR_KEY]) if NPZ_TR_KEY in npz.files else None
    if ts.shape[0] != cfg.n_rois:
        raise ValueError(f"{path}: expected {cfg.n_rois} ROIs, found {ts.shape[0]}")

    if npz_tr is None and record.tr is None:
        raise ValueError(f"{path}: no TR in the npz and none in the manifest")
    if npz_tr is not None and record.tr is not None and abs(npz_tr - record.tr) > 0.01:
        raise ValueError(f"{path}: npz TR {npz_tr} != manifest TR {record.tr}")
    return ts, (npz_tr if npz_tr is not None else record.tr)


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
