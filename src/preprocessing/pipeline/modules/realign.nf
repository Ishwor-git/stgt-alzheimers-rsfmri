// Motion correction (SPM12 spm_realign + spm_reslice).
// Estimates rigid-body motion from the slice-time corrected 4D NIfTI and
// reslices all volumes (writing the mean image for normalization and the
// realignment parameters for QC/motion-scrubbing later).

process REALIGN {

    tag { subject_id }

    publishDir "$params.output_dir", mode: 'copy', overwrite: true,
        saveAs: { it.toString().matches(/^(rp_.*_rest\.txt|mean.*_rest\.nii)$/) ? "${subject_id}/${it}" : null }

    input:
    tuple val(subject_id), path(nii)

    output:
    tuple val(subject_id), path("ra*_rest*.nii", arity: '1..*'),
        path("mean*_rest.nii"), emit: realigned
    path("rp_*_rest.txt"), emit: rp, optional: true

    script:
    """
    cat > realign.m <<'EOF'
    P = {'${nii.name}'};
    eoptions.quality = 0.9;
    eoptions.fwhm    = 5;
    eoptions.rtm     = 1;
    eoptions.interp  = 2;
    eoptions.wrap    = [0 0 0];
    eoptions.weight  = '';
    spm_realign(P, eoptions);
    roptions.which   = [2 1];
    roptions.interp  = 4;
    roptions.wrap    = [0 0 0];
    roptions.mask    = 1;
    roptions.prefix  = 'r';
    spm_reslice(P, roptions);
    EOF

    export MCR_CACHE_ROOT=/tmp/.mcr

    /opt/spm12/spm12 script realign.m
    """
}