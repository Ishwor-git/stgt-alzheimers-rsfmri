"""
Atlas seeding
--------------
Fills atlas_rois once at startup from the committed resources: labels via
RoiAtlas (same names the GB-IG report uses), MNI centroids from the two
NIfTIs merged with the SAME rule as modules/parcellate.nf -- Schaefer 1..200
-> ROI 0..199, Tian 1..16 -> ROI 200..215, cortex wins on overlap -- so row i
here is row i of every uploaded (216, T) matrix. Keep the two in sync.
"""

import nibabel as nib
import numpy as np
from sqlalchemy import select

from stgt_common.constants.atlas import (
    ATLAS_CORTEX_LABELS,
    ATLAS_CORTEX_NIFTI,
    ATLAS_SUBCORTEX_LABELS,
    ATLAS_SUBCORTEX_NIFTI,
)
from src.explainability.atlas import RoiAtlas

from ..db.models import AtlasRoi


def merged_atlas(cortex_path, subcortex_path):
    """Merged label volume (0 = background, 1..n), its affine, and n. Mirrors parcellate.nf."""
    cortex_img, subcortex_img = nib.load(cortex_path), nib.load(subcortex_path)
    cortex = np.rint(cortex_img.get_fdata()).astype(np.int16)
    subcortex = np.rint(subcortex_img.get_fdata()).astype(np.int16)
    if cortex.shape != subcortex.shape:
        raise ValueError(f"Atlas grids differ: cortex {cortex.shape} vs subcortex {subcortex.shape}")
    if not np.allclose(cortex_img.affine, subcortex_img.affine, atol=1e-3):
        raise ValueError("Atlas affines differ: centroids would not be in a common MNI space")

    n_cortex = int(cortex.max())
    atlas = cortex.copy()
    sub_only = (subcortex > 0) & (cortex == 0)
    atlas[sub_only] = subcortex[sub_only] + n_cortex
    return atlas, cortex_img.affine, n_cortex + int(subcortex.max())


def parcel_centroids(atlas, affine, n_rois):
    """(n_rois, 3) centroid of each parcel in MNI mm. Raises if any parcel has no voxels."""
    inside = atlas > 0
    ijk = np.argwhere(inside)                 # (V, 3) voxel indices, C order
    roi = atlas[inside].astype(np.int64) - 1  # same C order -> aligned with ijk
    counts = np.bincount(roi, minlength=n_rois)
    empty = np.flatnonzero(counts == 0)
    if empty.size:
        raise ValueError(f"Parcels with no voxels (0-based ROI ids): {empty.tolist()}")
    sums = np.zeros((n_rois, 3))
    np.add.at(sums, roi, ijk)
    return nib.affines.apply_affine(affine, sums / counts[:, None])


def load_roi_atlas(resources_dir):
    return RoiAtlas.from_files(resources_dir / ATLAS_CORTEX_LABELS,
                               resources_dir / ATLAS_SUBCORTEX_LABELS)


def build_atlas_rows(resources_dir):
    atlas = load_roi_atlas(resources_dir)
    volume, affine, n_rois = merged_atlas(resources_dir / ATLAS_CORTEX_NIFTI,
                                          resources_dir / ATLAS_SUBCORTEX_NIFTI)
    if n_rois != len(atlas):
        raise ValueError(f"Label files list {len(atlas)} ROIs but the NIfTIs contain {n_rois}")
    centroids = parcel_centroids(volume, affine, n_rois)
    return [
        AtlasRoi(index=r.index, label=r.label, hemisphere=r.hemisphere, network=r.network,
                 region=r.region, mni_x=float(x), mni_y=float(y), mni_z=float(z))
        for r, (x, y, z) in zip(atlas.rois, centroids)
    ]


def seed_atlas(session, resources_dir):
    """Insert the atlas if the table is empty, else verify it matches the files. Returns row count."""
    stored = session.scalars(select(AtlasRoi.label).order_by(AtlasRoi.index)).all()
    if stored:
        expected = [r.label for r in load_roi_atlas(resources_dir).rois]
        if list(stored) != expected:
            raise RuntimeError("atlas_rois table does not match the atlas files; "
                               "delete the database (storage/stgt.db) to reseed")
        return len(stored)

    rows = build_atlas_rows(resources_dir)
    session.add_all(rows)
    session.commit()
    return len(rows)
