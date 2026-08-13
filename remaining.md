# remaining.md

Tasks that are (a) deferred — all prerequisites available but intentionally not
being worked on right now — and (b) to be executed ASAP — blocked only by the
current lack of ADNI data / runtime environment checks.

## Deferred (prerequisites available, incomplete, not being done right now)

- **Slice time correction** — the DICOM timing groundwork already exists in
  `src/preprocessing/slice_time/inspection/` and the headers are available via
  pydicom, but the slice-time correction step itself is not yet implemented in
  the pipeline.

## To be executed ASAP (blocked only by data/runtime availability)

The Nextflow conversion pipeline (`pipeline/`) has been written but not yet
verified end-to-end because no ADNI data exists on this host yet.

1. End-to-end test of `pipeline/main.nf` on real ADNI DICOM data (or a small
   dummy DICOM set) once available.
2. Verify output parity with a manual `dcm2niix` run:
   `data/ADNI_NIFTI/{subject}/{subject}_rest.nii.gz` (+ `.json` sidecar).
3. Verify `nextflow run pipeline/main.nf -resume` caching and per-scan parallel
   execution.
4. Confirm the `nipy/dcm2niix` Docker image pulls and runs on the target
   machine (e.g., Colab).
5. Validate the subject-ID path-depth extraction (`parent.parent.parent.name`)
   against the actual ADNI directory layout.
6. Re-run the `slice_time/inspection/` scripts on the real scan to lock in
   Philips slice timing before implementing slice-time correction.
7. Run the full preprocessing chain on a small real cohort before scaling to
   the full dataset.
