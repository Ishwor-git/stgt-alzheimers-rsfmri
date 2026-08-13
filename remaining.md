# remaining.md

Tasks that are (a) deferred — all prerequisites available but intentionally not
being worked on right now — and (b) to be executed ASAP — blocked only by the
current lack of ADNI data / runtime environment checks.

## Deferred

Nothing is currently deferred.

## To be executed ASAP (blocked only by data/runtime availability)

The Nextflow preprocessing pipeline (`src/preprocessing/pipeline/`) has been
written but not yet verified end-to-end because no ADNI data exists on this
host yet. Everything below is run on the target machine (data + Docker).

1. Pull the Docker images and confirm they run:
   - `nipy/dcm2niix:latest` (conversion)
   - `nipy/nipype:latest` (slice-order detection)
   - `spm/spm12:standalone` (slice timing — large, multi-GB pull)
2. End-to-end test of `src/preprocessing/pipeline/main.nf` on real ADNI DICOM
   data (or a small dummy DICOM set) once available.
3. Verify conversion output parity with a manual `dcm2niix` run:
   `data/ADNI_NIFTI/{subject}/{subject}_rest.nii.gz` (+ `.json` sidecar).
4. Verify `nextflow run src/preprocessing/pipeline/main.nf -resume` caching and
   per-scan parallel execution.
5. Validate the subject-ID path-depth extraction (`parent.parent.parent.name`)
   against the actual ADNI directory layout.
6. Verify `DETECT_SLICE_ORDER` output (`slice_order.txt`, `tr.txt`) matches the
   manual `slice_time/inspection/` scripts on the real scan (Philips private tag
   `0x2001,0x100a`, TriggerTime, TemporalPosition).
7. Verify `SLICE_TIMING` runs under `spm/spm12:standalone`: check `run_spm12.sh`
   invocation, `refslice` = mid-slice sanity, output `a{subject}_rest.nii`
   naming and publication into `data/ADNI_NIFTI/{subject}/`.
8. Run the full preprocessing chain on a small real cohort before scaling to
   the full dataset.