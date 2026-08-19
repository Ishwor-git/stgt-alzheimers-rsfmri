# remaining.md

Multi-step plan for completing rs-fMRI preprocessing. Stage 1 (DICOM→NIfTI +
slice-time correction) is **verified end-to-end** on a 2-subject smoke test; the
stages below extend the pipeline to the model's input contract
(`{subject}_roi_timeseries_filtered.npz`, shape `(200, T)`).

## Done & verified

- `src/preprocessing/pipeline/` runs end-to-end: CONVERT_DICOM (dcm2niix) →
  DETECT_SLICE_ORDER → SLICE_TIMING (SPM12). Verified on `031_S_4005`,
  `136_S_4269` (0 failed tasks). Outputs land in `data/ADNI_NIFTI/<subject>/`.
- Docker images in use (the ones in the original docs are stale):
  - `xnat/dcm2niix:latest` (conversion)
  - `stgt/slice-detect:latest` (slice-order detection; python:3.12-slim + pydicom,
    built from `docker/slice-detect.Dockerfile`)
  - `ghcr.io/spm/spm-docker:docker-matlab` (SPM12 r7771 standalone, via
    `--entrypoint /usr/bin/env` + `/opt/spm12/spm12 script`)
- Fixes applied along the way: tuple output syntax `val(x)`, `publishDir` moved to
  top of process (Nextflow 26 swallows it after `output:`), `tuple` input
  declarations for tuple channels, plain `join()` (the `by:` variant is broken in
  this Nextflow), SPM `timing` arg (prefix is arg 5, `timing=[TA/(nslices-1), TR-TA]`).

## Remaining: multi-step preprocessing plan

### Step 0 — Build parcellation container
Build `stgt/parcellate:latest` from a new `docker/parcellate.Dockerfile`
(`python:3.12-slim` + `nibabel` + `scipy` + `numpy`).
```
docker build -t stgt/parcellate:latest -f src/preprocessing/pipeline/docker/parcellate.Dockerfile src/preprocessing/pipeline/docker
```

### Step 1 — Fetch resources (commit to git)
Into `src/preprocessing/pipeline/resources/`:
- SPM12 templates: `EPI.nii`, `TPM.nii` (spm/spm12 repo, matches image rev r7771)
  → MNI152 normalization.
- Atlas: `Schaefer2018_200Parcels_7Networks_order_MNI152_2mm.nii.gz`
  (SchaeferLab/Schaefer2018). Normalize to 2 mm so subject grids match the atlas.

### Step 2 — Add Nextflow modules (`src/preprocessing/pipeline/modules/`)
| File | Process | Stage | Output |
|---|---|---|---|
| `realign.nf` | REALIGN | SPM `spm_realign` estwrite | `ra<subj>_rest.nii`, `meanra*`, `rp_*.txt` |
| `normalize.nf` | NORMALIZE | SPM `spm_normalise` (EPI template) + `spm_write_sn` | `wra<subj>_rest.nii` |
| `smooth.nf` | SMOOTH | SPM `spm_smooth` FWHM 6 mm | `swra<subj>_rest.nii` |
| `parcellate.nf` | PARCELLATE | stgt/parcellate: extract mean BOLD per ROI | `<subj>_roi_timeseries.npz` (200×T) + CSV |
| `bandpass.nf` | BANDPASS | scipy Butterworth 0.01–0.1 Hz on ROI series | `<subj>_roi_timeseries_filtered.npz` |

- SPM processes reuse `ghcr.io/spm/spm-docker:docker-matlab` +
  `--entrypoint /usr/bin/env`; verified `spm_realign/normalise/smooth` exist in
  the compiled binary.
- Module files re-use the `publishDir` + `saveAs:` + `tuple` input conventions.

### Step 3 — Wire `main.nf` + `nextflow.config`
- Chain: `SLICE_TIMING → REALIGN → NORMALIZE → SMOOTH → PARCELLATE → BANDPASS`,
  joined on `subject_id` with plain `join()`.
- Add params for template/atlas paths; per-process container/CPU/memory overrides.

### Step 4 — Smoke test (2 subjects)
`nextflow run src/preprocessing/pipeline/main.nf --input_dir /tmp/stgt_smoke/ADNI -resume`
- Reuses cached SLICE_TIMING work; runs the 5 new stages.
- Verify per subject: `swra*_rest.nii` exists, `rp_*.txt` written, final
  `(200, 140)` filtered npz, 0 failed tasks.

### Step 5 — Full cohort run + QC
`nextflow run src/preprocessing/pipeline/main.nf -resume` (input `data/ADNI`)
- 50 subjects × 3 SPM stages ≈ 5–10 h wall-clock (SPM startup ~1–2 min/task,
  run in parallel, resumable).
- QC: all subjects have `(200, 140)` npz; movement parameters exported; no failed
  tasks; spot-check a few ROI series against a manual extraction.

### Step 6 — Housekeeping
- Update `docs/preprocessing/*.md` (verified status, correct image names, new
  stages) and this file once Step 5 passes.
- Add `.nextflow.log.*` to `.gitignore`.
