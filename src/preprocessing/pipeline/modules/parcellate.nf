// Schaefer-200 parcellation.
// Loads the smoothed normalized BOLD images (4D or per-volume 3D) onto the
// template grid, averages voxels per Schaefer parcel, and writes a (200, T)
// ROI time series plus the TR read from the image header.

process PARCELLATE {

    tag { subject_id }

    publishDir "$params.output_dir", mode: 'copy', overwrite: true,
        saveAs: { it.toString().matches(/^roi_timeseries\.npy$/) ? "${subject_id}/${it}" : null }

    input:
    tuple val(subject_id), path(smoothed)
    path atlas

    output:
    tuple val(subject_id), path("roi_timeseries.npy"), path("tr.txt"), emit: parcellated

    script:
    """
    export ATLAS="${atlas}"
    python3 - <<'EOF'
    import glob
    import os

    import nibabel as nib
    import numpy as np

    atlas = nib.load(os.environ['ATLAS']).get_fdata().astype(np.int16)
    files = sorted(glob.glob('swra*_rest*.nii'))
    if len(files) == 1:
        img = nib.load(files[0])
        data = img.get_fdata()
    else:
        img = nib.concat_images([nib.load(f) for f in files], axis=3)
        data = img.get_fdata()

    data = np.asarray(data, dtype=np.float32)
    zooms = img.header.get_zooms()
    tr = zooms[3] if len(zooms) > 3 and zooms[3] > 0 else 3.0

    t = data.shape[3]
    flat = data.reshape(-1, t)
    roi = atlas.ravel()
    valid = roi > 0
    roi_idx = roi[valid] - 1
    roi_ts = np.zeros((200, t), dtype=np.float64)
    np.add.at(roi_ts, roi_idx, flat[valid])
    counts = np.bincount(roi_idx, minlength=200).astype(np.float64)
    roi_ts /= counts[:, None]

    np.save('roi_timeseries.npy', roi_ts)
    with open('tr.txt', 'w') as fh:
        fh.write(str(tr))
    EOF
    """
}