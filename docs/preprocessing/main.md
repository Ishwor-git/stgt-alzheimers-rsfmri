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
- `input_dir = data/ADNI` (real data lives at `data/ADNI_data`; pass
  `--input_dir data/ADNI_data`), `output_dir = data/ADNI_NIFTI`.
- Docker images: `xnat/dcm2niix:latest` (conversion),
  `stgt/slice-detect:latest` (slice-order detection; python:3.12-slim +
  pydicom), `ghcr.io/spm/spm-docker:docker-matlab` (SPM12 r7771 standalone,
  via `--entrypoint /usr/bin/env` + `/opt/spm12/spm12 script`),
  `stgt/parcellate:latest` (parcellation + band-pass; python:3.12-slim
  + nibabel + scipy + numpy).
- Atlas: Schaefer-200 7-network (`atlas`) + Tian S1 3T subcortex
  (`subcortex_atlas`), both FSL MNI152 2 mm (91×109×91), merged in `PARCELLATE`
  into **216 ROIs** (Schaefer → ROI 0–199, Tian → ROI 200–215; cortex wins on
  the 74 overlapping voxels). Label files for reports:
  `resources/Schaefer2018_200Parcels_7Networks_order.txt`,
  `resources/Tian_Subcortex_S1_3T_label.txt`.
- TR: read **only from the DICOM headers** (`DETECT_SLICE_ORDER` → `tr.txt`,
  hard error if missing), joined into `PARCELLATE` (warns if the NIfTI header
  disagrees) and saved by `BANDPASS` into the npz as `tr`.

Final output per scan: `data/ADNI_NIFTI/<subject>/roi_timeseries_filtered.npz`
with keys `roi_timeseries` (216 × T) and `tr` (seconds).

## Run

```
nextflow run src/preprocessing/pipeline/main.nf -resume
```

`-resume` caches completed per-scan work so interrupted runs do not restart the
whole cohort.

## Status

All eight stages are implemented and **verified end-to-end** on a 3-subject smoke
test (`002_S_0295`, `002_S_0413`, `002_S_0685`): `CONVERT_DICOM →
DETECT_SLICE_ORDER → SLICE_TIMING → REALIGN → NORMALIZE → SMOOTH → PARCELLATE →
BANDPASS`, 0 failed tasks, final `roi_timeseries_filtered.npz` of shape
`(200, 140)` for every subject. *(Before the Tian S1 / DICOM-TR change; outputs
must be regenerated with `-resume`, which re-runs only PARCELLATE and BANDPASS,
to get the 216-ROI npz with `tr`.)* Motion parameters (`rp_*.txt`) are published for
QC. See `../../report/midterm_2ndcheckpoint_report.tex` for the checkpoint write-up
and `../../remaining.md` for the run history.

Key verification fixes applied:
- Smoothing FWHM set to **6 mm** (was 8 mm).
- `smooth.m` fixed to smooth the 4D normalized volume as a whole (SPM writes a
  single 4D `wra*_rest.nii`; the old per-volume indexing crashed).
- Band-pass high cutoff capped at `0.95 × Nyquist` (TR≈6 s subjects have Nyquist
  ≈0.083 Hz, below the nominal 0.1 Hz ceiling).
- `REALIGN` now declares/exports `rp_*_rest.txt` (was produced but not published).
- Local executor concurrency limited to 1 SPM task (`executor.queueSize = 1`,
  SPM memory 6 GB) to avoid OOM on the 14 GB build host.

## Isolating Enhanced multi-frame scans

Some Philips scans (Ingenia / Achieva) are stored as one **Enhanced MR** DICOM
holding every frame (e.g. 006_S_4150, 006_S_4153, 130_S_4250 in the local 50).
`DETECT_SLICE_ORDER` reads only top-level tags, so these fail with
"RepetitionTime (0018,0080) missing" and, with `errorStrategy = 'retry'`, abort
the whole run. Until multi-frame support is added, move those subjects (all
their visits) out of the pipeline input with
`screening/isolate_enhanced_dicom.py` (standard-library Python, no pydicom):

```bash
# dry run: lists every scan as classic / enhanced / unknown, moves nothing
python3 src/preprocessing/screening/isolate_enhanced_dicom.py \
    --input data/ADNI_data --quarantine data/ADNI_enhanced

# move the flagged subjects; appends to data/ADNI_enhanced/isolated_subjects.csv
python3 src/preprocessing/screening/isolate_enhanced_dicom.py \
    --input data/ADNI_data --quarantine data/ADNI_enhanced --apply
```

- Detection reads one file per scan directory: the Media Storage SOP Class UID
  `(0002,0002)`, or the dataset's `(0008,0016)` when the file meta leaves it out
  (site 031 exports do). SOP classes `1.2.840.10008.5.1.4.1.1.4.1/.3/.4` count as
  enhanced; unreadable files are reported as `unknown` and never moved.
- The quarantine folder must be outside the input folder (the pipeline globs
  `**/*.dcm`); an existing destination is reported and left alone (exit code 1).
- For a symlinked input (e.g. `data/ADNI_train_smoke`) the link is moved, not the data.
- Restore (once multi-frame support exists):
  `mv data/ADNI_enhanced/<subject> data/ADNI_data/`, or for every isolated subject:
  `for d in data/ADNI_enhanced/*/; do mv "$d" data/ADNI_data/; done`
