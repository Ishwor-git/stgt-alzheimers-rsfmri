// Slice-time correction.
// Automatically detects the slice acquisition order from the DICOM headers
// (replicating the logic in src/preprocessing/slice_time/inspection/) and runs
// SPM12 spm_slice_timing on the converted 4D NIfTI.

process DETECT_SLICE_ORDER {

    tag { subject_id }

    input:
    tuple path(dcm_dir), val(subject_id)

    output:
    tuple val(subject_id), path("slice_order.txt"), path("tr.txt"), emit: timing

    script:
    """
    python3 - <<'EOF'
    import glob
    import os

    import pydicom

    files = sorted(glob.glob(os.path.join('${dcm_dir}', '*.dcm')))

    records = []
    for f in files:
        d = pydicom.dcmread(f, stop_before_pixels=True)
        records.append({
            'file': f,
            'slice_number_mr': int(d.get((0x2001, 0x100a)).value)
                if (0x2001, 0x100a) in d else None,
            'slice_location': d.get('SliceLocation'),
            'acquisition_time': d.get('AcquisitionTime'),
            'trigger_time': d.get('TriggerTime'),
            'temporal_position': d.get('TemporalPositionIdentifier'),
            'repetition_time': d.get('RepetitionTime'),
        })

    def _to_float(v):
        try:
            return float(v)
        except (TypeError, ValueError):
            return None

    # Acquisition order is derived from the slices of the first volume,
    # sorted by trigger time (per the slice_time/inspection scripts).
    vol1 = [r for r in records if r['temporal_position'] == '1']
    if not vol1:
        vol1 = records
    vol1.sort(key=lambda r: (_to_float(r['trigger_time']) is None,
                             _to_float(r['trigger_time'])))
    slice_order = [r['slice_number_mr'] for r in vol1 if r['slice_number_mr'] is not None]
    if not slice_order:
        slice_order = list(range(1, len(vol1) + 1))

    tr = _to_float(records[0]['repetition_time'])
    if tr is None:
        # No silent fallback: a guessed TR would corrupt slice timing,
        # band-pass filtering and the model's time windows.
        raise SystemExit("RepetitionTime (0018,0080) missing from DICOM headers in ${dcm_dir}")
    elif tr > 100:
        tr = tr / 1000.0  # milliseconds -> seconds

    with open('slice_order.txt', 'w') as fh:
        fh.write(' '.join(str(s) for s in slice_order))
    with open('tr.txt', 'w') as fh:
        fh.write(str(tr))
    EOF
    """
}

process SLICE_TIMING {

    tag { subject_id }

    publishDir "$params.output_dir", mode: 'copy', overwrite: true,
        saveAs: { "${subject_id}/${it}" }

    input:
    tuple path(nii), path(slice_order), path(tr), val(subject_id)

    output:
    tuple val(subject_id), path("a${subject_id}_rest.nii"), emit: nii

    script:
    """
    gunzip -f -k "${nii}"

    cat > slice_timing.m <<'EOF'
    P = {'${nii.simpleName}.nii'};
    so = load('${slice_order}');
    so = so(:)';
    tr = load('${tr}');
    nslices = numel(so);
    TA = tr - tr / nslices;
    timing = [TA / (nslices - 1), tr - TA];
    refslice = floor(nslices / 2) + 1;
    spm_slice_timing(P, so, refslice, timing, 'a');
    EOF

    export MCR_CACHE_ROOT=/tmp/.mcr

    /opt/spm12/spm12 script slice_timing.m
    """
}