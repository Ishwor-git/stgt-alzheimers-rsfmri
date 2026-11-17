#!/usr/bin/env nextflow

// STGT preprocessing pipeline (DICOM -> NIfTI conversion + slice-time correction).
// Conversion logic: src/preprocessing/conversion/conversion2nii.bash
// Slice-order detection: src/preprocessing/slice_time/inspection/

nextflow.enable.dsl = 2

params.input_dir  = "$projectDir/../../../data/ADNI"
params.output_dir = "$projectDir/../../../data/ADNI_NIFTI"

include { CONVERT_DICOM } from './modules/convert_dicom'
include { DETECT_SLICE_ORDER; SLICE_TIMING } from './modules/slice_timing'
include { REALIGN } from './modules/realign'
include { NORMALIZE } from './modules/normalize'
include { SMOOTH } from './modules/smooth'
include { PARCELLATE } from './modules/parcellate'
include { BANDPASS } from './modules/bandpass'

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

    slice_timed  = SLICE_TIMING(
        CONVERT_DICOM.out.nifti
            | join(DETECT_SLICE_ORDER.out.timing)
            | map { sid, nii, so, tr -> tuple(nii, so, tr, sid) }
    )

    realigned    = REALIGN(slice_timed.nii)
    normalized   = NORMALIZE(realigned.realigned, Channel.value(params.spm_template))
    smoothed     = SMOOTH(normalized.normalized)
    // TR from the DICOM headers (DETECT_SLICE_ORDER), joined back in by subject_id
    parcellated  = PARCELLATE(
        smoothed.smoothed
            | join(DETECT_SLICE_ORDER.out.timing)
            | map { sid, files, so, tr -> tuple(sid, files, tr) },
        Channel.value(params.atlas),
        Channel.value(params.subcortex_atlas)
    )
    filtered     = BANDPASS(parcellated.parcellated)

    filtered.filtered.view { sid, npz -> "BANDPASS complete: ${sid} -> ${npz.name}" }
}