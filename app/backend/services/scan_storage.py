"""Persist a validated scan: canonical npz under uploads/ + a Scan row."""

import hashlib
import os
import uuid

import numpy as np
from sqlalchemy import select

from stgt_common.constants.scan_file import NPZ_TIMESERIES_KEY, NPZ_TR_KEY

from ..db.models import Scan


def content_sha256(ts, tr):
    """Hash of the array content (not the zip bytes, which carry timestamps)."""
    h = hashlib.sha256(np.ascontiguousarray(ts, dtype=np.float64).tobytes())
    h.update(np.float64(tr).tobytes())
    return h.hexdigest()


def store_scan(db, settings, ts, tr, subject_label=None):
    """Returns (scan, ids of earlier scans with identical content)."""
    sha = content_sha256(ts, tr)
    duplicates = db.scalars(select(Scan.id).where(Scan.sha256 == sha).order_by(Scan.id)).all()

    rel_path = f"uploads/{uuid.uuid4().hex}.npz"
    final = settings.storage_dir / rel_path
    tmp = final.with_name(final.stem + ".tmp.npz")   # savez keeps the .npz suffix
    np.savez_compressed(tmp, **{NPZ_TIMESERIES_KEY: ts, NPZ_TR_KEY: np.float64(tr)})
    os.replace(tmp, final)

    scan = Scan(subject_label=subject_label, file_path=rel_path, sha256=sha,
                n_rois=ts.shape[0], n_volumes=ts.shape[1], tr=tr,
                duration_s=ts.shape[1] * tr)
    try:
        db.add(scan)
        db.commit()
    except Exception:
        db.rollback()
        final.unlink(missing_ok=True)
        raise
    return scan, list(duplicates)
