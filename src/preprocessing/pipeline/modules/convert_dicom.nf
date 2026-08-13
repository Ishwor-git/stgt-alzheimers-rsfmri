// Per-scan DICOM -> NIfTI conversion.
// One process per DICOM scan directory. Reproduces the dcm2niix invocation from
// src/preprocessing/conversion/conversion2nii.bash (same flags: -z y -b y -ba y,
// -f <subject>_rest), writing outputs into data/ADNI_NIFTI/<subject>/.

process CONVERT_DICOM {

    tag { subject_id }

    input:
    path dcm_dir
    val  subject_id

    output:
    path "${subject_id}_rest.nii.gz", emit: nifti
    path "${subject_id}_rest.json",   emit: json,  optional: true

    publishDir "$params.output_dir/${subject_id}", mode: 'copy', overwrite: true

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
