#!/usr/bin/env nextflow

// STGT preprocessing pipeline (DICOM -> NIfTI conversion only).
// Source of truth for conversion logic: src/preprocessing/conversion/conversion2nii.bash

nextflow.enable.dsl = 2

params.input_dir  = "$projectDir/../data/ADNI"
params.output_dir = "$projectDir/../data/ADNI_NIFTI"

include { CONVERT_DICOM } from './modules/convert_dicom'

workflow {

    Channel.fromPath("${params.input_dir}/**/*.dcm", checkIfExists: true)
        | map { it.parent }
        | unique
        | map { dcm_dir ->
            def subject_id = dcm_dir.parent.parent.parent.name
            [ dcm_dir, subject_id ]
        }
        | CONVERT_DICOM
}
