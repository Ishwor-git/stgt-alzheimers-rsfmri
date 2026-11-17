"""Atlas seeding: parcellate.nf merge rule, centroids, real 216-ROI atlas, idempotency."""

import nibabel as nib
import numpy as np
import pytest
from sqlalchemy import select

from app.backend.db.models import AtlasRoi
from app.backend.db.session import init_db
from app.backend.services.atlas_seed import merged_atlas, parcel_centroids, seed_atlas
from app.backend.settings import Settings

RESOURCES = Settings().resources_dir


def _nifti(path, data, affine=None):
    nib.save(nib.Nifti1Image(data.astype(np.int16), np.eye(4) if affine is None else affine), path)
    return path


@pytest.fixture
def toy_atlases(tmp_path):
    cortex = np.zeros((4, 4, 4))
    cortex[0, 0, 0] = 1
    cortex[1, 1, 1] = 2
    sub = np.zeros((4, 4, 4))
    sub[1, 1, 1] = 1          # overlaps cortex parcel 2 -> cortex wins
    sub[3, 3, 3] = 1          # subcortex-only -> label 1 + 2 = 3
    sub[3, 3, 2] = 1
    return _nifti(tmp_path / "c.nii.gz", cortex), _nifti(tmp_path / "s.nii.gz", sub)


@pytest.fixture
def db(tmp_path):
    session = init_db(Settings(storage_dir=tmp_path / "storage"))()
    yield session
    session.close()


def test_merge_rule_matches_parcellate(toy_atlases):
    atlas, _, n = merged_atlas(*toy_atlases)
    assert n == 3
    assert atlas[1, 1, 1] == 2   # cortex wins on overlap
    assert atlas[3, 3, 3] == 3   # subcortex offset by n_cortex
    assert atlas[3, 3, 2] == 3


def test_centroids_with_identity_affine(toy_atlases):
    atlas, affine, n = merged_atlas(*toy_atlases)
    c = parcel_centroids(atlas, affine, n)
    np.testing.assert_allclose(c, [[0, 0, 0], [1, 1, 1], [3, 3, 2.5]])


def test_empty_parcel_raises():
    atlas = np.zeros((3, 3, 3), dtype=np.int16)
    atlas[0, 0, 0] = 1
    with pytest.raises(ValueError, match=r"\[1\]"):
        parcel_centroids(atlas, np.eye(4), 2)


def test_grid_mismatch_raises(tmp_path):
    a = _nifti(tmp_path / "a.nii.gz", np.ones((4, 4, 4)))
    b = _nifti(tmp_path / "b.nii.gz", np.ones((4, 4, 5)))
    with pytest.raises(ValueError, match="grids differ"):
        merged_atlas(a, b)


def test_affine_mismatch_raises(tmp_path):
    shifted = np.eye(4)
    shifted[0, 3] = 2.0
    a = _nifti(tmp_path / "a.nii.gz", np.ones((4, 4, 4)))
    b = _nifti(tmp_path / "b.nii.gz", np.ones((4, 4, 4)), shifted)
    with pytest.raises(ValueError, match="affines differ"):
        merged_atlas(a, b)


def test_real_atlas_seed(db):
    assert seed_atlas(db, RESOURCES) == 216
    rows = db.scalars(select(AtlasRoi).order_by(AtlasRoi.index)).all()
    assert [r.index for r in rows] == list(range(216))

    hip_rh, hip_lh = rows[200], rows[208]
    assert (hip_rh.label, hip_lh.label) == ("HIP-rh", "HIP-lh")
    assert hip_rh.network == hip_lh.network == "Subcortex"
    assert hip_rh.mni_x > 0 > hip_lh.mni_x          # right = +x in MNI

    xyz = np.array([[r.mni_x, r.mni_y, r.mni_z] for r in rows])
    assert (np.abs(xyz[:, 0]) < 80).all()
    assert ((xyz[:, 1] > -110) & (xyz[:, 1] < 80)).all()
    assert ((xyz[:, 2] > -60) & (xyz[:, 2] < 85)).all()

    pcc = [r for r in rows if r.region == "pCunPCC"]
    assert pcc and all(r.network == "Default" for r in pcc)


def test_seed_is_idempotent_and_detects_drift(db):
    seed_atlas(db, RESOURCES)
    assert seed_atlas(db, RESOURCES) == 216
    assert db.query(AtlasRoi).count() == 216

    db.get(AtlasRoi, 0).label = "tampered"
    db.commit()
    with pytest.raises(RuntimeError, match="does not match"):
        seed_atlas(db, RESOURCES)
