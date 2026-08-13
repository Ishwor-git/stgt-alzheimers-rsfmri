# Preprocessing

Converts raw ADNI DICOM into slice-time-corrected 4D NIfTI volumes, ready for
functional-connectivity analysis. Orchestrated by a **Nextflow** pipeline that
wraps the existing scripts without duplicating their logic.

## Data flow

```
data/ADNI/**/*.dcm
        │
        ▼
CONVERT_DICOM ─────────────► data/ADNI_NIFTI/<subject>/<subject>_rest.nii.gz (+ .json)
        │
        ▼
DETECT_SLICE_ORDER ────────► slice_order.txt, tr.txt   (from DICOM headers)
        │
        ▼
SLICE_TIMING (SPM12) ──────► data/ADNI_NIFTI/<subject>/a<subject>_rest.nii
```

- `CONVERT_DICOM` wraps the original `conversion2nii.bash` dcm2niix invocation
  (same flags) but runs **one process per scan directory** (parallel, resumable).
- `DETECT_SLICE_ORDER` + `SLICE_TIMING` implement slice-time correction using
  SPM12 `spm_slice_timing`. Slice order is auto-detected from the DICOM headers
  (replicating the logic in the slice-time inspection scripts) rather than
  hardcoded.

## File index

| Source | Doc |
|---|---|
| `conversion/conversion2nii.bash` | [conversion2nii.md](conversion2nii.md) |
| `slice_time/inspection/*.py` (4 scripts) | [slice_time_inspection.md](slice_time_inspection.md) |
| `pipeline/main.nf`, `pipeline/nextflow.config` | [nextflow_pipeline.md](nextflow_pipeline.md) |
| `pipeline/modules/convert_dicom.nf` | [convert_dicom.md](convert_dicom.md) |
| `pipeline/modules/slice_timing.nf` | [slice_timing.md](slice_timing.md) |

## Key parameters (defaults)

- Window/stride/filtering etc. apply to the *later* connectivity stage; this
  stage's fixed params are the dcm2niix flags and SPM `refslice` = mid-slice.
- `input_dir = data/ADNI`, `output_dir = data/ADNI_NIFTI`.
- Docker images: `nipy/dcm2niix:latest`, `nipy/nipype:latest`,
  `spm/spm12:standalone`.

## Run

```
nextflow run src/preprocessing/pipeline/main.nf -resume
```

`-resume` caches completed per-scan work so interrupted runs do not restart the
whole cohort.

## Status

Conversion and slice-time correction are implemented but **not yet verified
end-to-end** (no ADNI data on this host). See `../../remaining.md` for the ASAP
verification checklist. Motion correction, MNI normalization, spatial smoothing,
band-pass filtering, and Schaefer-200 ROI extraction are not yet implemented.
