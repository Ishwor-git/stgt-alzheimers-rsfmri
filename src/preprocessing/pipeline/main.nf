#!/usr/bin/env nextflow

// STGT preprocessing pipeline (DICOM -> NIfTI conversion + slice-time correction).
// Conversion logic: src/preprocessing/conversion/conversion2nii.bash
// Slice-order detection: src/preprocessing/slice_time/inspection/

nextflow.enable.dsl = 2

params.input_dir  = "$projectDir/../../../data/ADNI"
params.output_dir = "$projectDir/../../../data/ADNI_NIFTI"

include { CONVERT_DICOM } from './modules/convert_dicom'
include { DETECT_SLICE_ORDER; SLICE_TIMING } from './modules/slice_timing'

workflow {

    reads = Channel.fromPath("${params.input_dir}/**/*.dcm", checkIfExists: true)
        | map { it.parent }
        | unique
        | map { dcm_dir ->
            def subject_id = dcm_dir.parent.parent.parent.name
            tuple(dcm_dir, subject_id)
        }

    reads | CONVERT_DICOM
    reads | DETECT_SLICE_ORDER

    CONVERT_DICOM.out.nifti
        | join(DETECT_SLICE_ORDER.out.timing)
        | map { sid, nii, so, tr -> tuple(nii, so, tr, sid) }
        | SLICE_TIMING
}