// Schaefer-200 (cortex) + Tian S1 (subcortex) parcellation -> 216 ROIs.
// Loads the smoothed normalized BOLD images (4D or per-volume 3D) on the
// 91x109x91 2 mm template grid, merges the two atlases (Schaefer 1..200 ->
// ROI 0..199, Tian 1..16 -> ROI 200..215; cortex wins on the few overlapping
// voxels), averages voxels per parcel, and writes a (216, T) ROI time series.
//
// The TR comes from the DICOM headers (DETECT_SLICE_ORDER), not from the NIfTI
// header, which SPM normalisation does not reliably preserve. A mismatch with
// the header is reported as a warning.
//
// Fails loudly if the BOLD grid differs from the atlas grid or if any parcel
// has no voxels on the grid.

process PARCELLATE {

    tag { subject_id }

    publishDir "$params.output_dir", mode: 'copy', overwrite: true,
        saveAs: { it.toString().matches(/^roi_timeseries\.npy$/) ? "${subject_id}/${it}" : null }

    input:
    tuple val(subject_id), path(smoothed), path(tr_file, stageAs: 'tr_dicom.txt')
    path atlas
    path subcortex_atlas

    output:
    tuple val(subject_id), path("roi_timeseries.npy"), path("tr.txt"), emit: parcellated

    script:
    """
    export ATLAS="${atlas}"
    export SUBCORTEX_ATLAS="${subcortex_atlas}"
    python3 - <<'EOF'
    import glob
    import os
    import sys

    import nibabel as nib
    import numpy as np

    cortex = np.rint(nib.load(os.environ['ATLAS']).get_fdata()).astype(np.int16)
    subcortex = np.rint(nib.load(os.environ['SUBCORTEX_ATLAS']).get_fdata()).astype(np.int16)
    if cortex.shape != subcortex.shape:
        raise SystemExit(f"Atlas grids differ: cortex {cortex.shape} vs subcortex {subcortex.shape}")

    n_cortex, n_sub = int(cortex.max()), int(subcortex.max())
    atlas = cortex.copy()
    sub_only = (subcortex > 0) & (cortex == 0)
    atlas[sub_only] = subcortex[sub_only] + n_cortex
    n_rois = n_cortex + n_sub

    files = sorted(glob.glob('swra*_rest*.nii'))
    if len(files) == 1:
        img = nib.load(files[0])
        data = img.get_fdata()
    else:
        img = nib.concat_images([nib.load(f) for f in files], axis=3)
        data = img.get_fdata()
    data = np.asarray(data, dtype=np.float32)

    with open('tr_dicom.txt') as fh:
        tr = float(fh.read())
    zooms = img.header.get_zooms()
    header_tr = float(zooms[3]) if len(zooms) > 3 and zooms[3] > 0 else None
    if header_tr is not None and abs(header_tr - tr) > 0.01:
        print(f"WARNING: NIfTI header TR {header_tr} != DICOM TR {tr}; using DICOM TR",
              file=sys.stderr)

    if data.shape[:3] != atlas.shape:
        raise SystemExit(f"BOLD grid {data.shape[:3]} does not match atlas grid {atlas.shape}")

    t = data.shape[3]
    flat = data.reshape(-1, t)
    roi = atlas.ravel()
    valid = roi > 0
    roi_idx = roi[valid] - 1
    roi_ts = np.zeros((n_rois, t), dtype=np.float64)
    np.add.at(roi_ts, roi_idx, flat[valid])
    counts = np.bincount(roi_idx, minlength=n_rois).astype(np.float64)
    empty = np.flatnonzero(counts == 0)
    if empty.size:
        raise SystemExit(f"Parcels with no voxels on the grid (0-based ROI ids): {empty.tolist()}")
    roi_ts /= counts[:, None]

    np.save('roi_timeseries.npy', roi_ts)
    with open('tr.txt', 'w') as fh:
        fh.write(str(tr))
    EOF
    """
}
