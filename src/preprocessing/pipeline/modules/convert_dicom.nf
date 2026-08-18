// Per-scan DICOM -> NIfTI conversion.
// One process per DICOM scan directory. Reproduces the dcm2niix invocation from
// src/preprocessing/conversion/conversion2nii.bash (same flags: -z y -b y -ba y,
// -f <subject>_rest), writing outputs into data/ADNI_NIFTI/<subject>/.

process CONVERT_DICOM {

    tag { subject_id }

    publishDir "$params.output_dir", mode: 'copy', overwrite: true,
        saveAs: { "${subject_id}/${it}" }

    input:
    tuple path(dcm_dir), val(subject_id)

    output:
    tuple val(subject_id), path("${subject_id}_rest.nii.gz"), emit: nifti
    path "${subject_id}_rest.json",   emit: json,  optional: true

    script:
    """
    dcm2niix \\
        -z y \\
        -b y \\
        -ba y \\
        -f "${subject_id}_rest" \\
        -o . \\
        "${dcm_dir}"
    """
}
