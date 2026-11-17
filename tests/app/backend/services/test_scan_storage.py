"""store_scan: canonical file, content hash, duplicates, no orphan files."""

import numpy as np
import pytest

from app.backend.db.session import init_db
from app.backend.services.scan_storage import content_sha256, store_scan


@pytest.fixture
def db(backend_settings):
    session = init_db(backend_settings)()
    yield session
    session.close()


def _ts(seed=0):
    return np.random.default_rng(seed).standard_normal((216, 50))


def test_stored_file_is_canonical(db, backend_settings):
    scan, dups = store_scan(db, backend_settings, _ts(), 3.0, "RID-1")
    assert dups == []
    path = backend_settings.storage_dir / scan.file_path
    with np.load(path, allow_pickle=False) as npz:
        assert set(npz.files) == {"roi_timeseries", "tr"}
        np.testing.assert_array_equal(npz["roi_timeseries"], _ts())
        assert float(npz["tr"]) == 3.0
    assert (scan.n_rois, scan.n_volumes, scan.duration_s) == (216, 50, 150.0)
    assert list(backend_settings.uploads_dir.iterdir()) == [path]   # no .tmp left behind


def test_hash_depends_on_content_only():
    assert content_sha256(_ts(), 3.0) == content_sha256(_ts().copy(order="F"), 3.0)
    assert content_sha256(_ts(), 3.0) != content_sha256(_ts(), 0.607)
    assert content_sha256(_ts(0), 3.0) != content_sha256(_ts(1), 3.0)


def test_duplicate_reported(db, backend_settings):
    first, _ = store_scan(db, backend_settings, _ts(), 3.0)
    second, dups = store_scan(db, backend_settings, _ts(), 3.0)
    assert dups == [first.id] and second.id != first.id


def test_failed_insert_leaves_no_file(db, backend_settings, monkeypatch):
    def boom():
        raise RuntimeError("db down")
    monkeypatch.setattr(db, "commit", boom)
    with pytest.raises(RuntimeError):
        store_scan(db, backend_settings, _ts(), 3.0)
    assert list(backend_settings.uploads_dir.iterdir()) == []
