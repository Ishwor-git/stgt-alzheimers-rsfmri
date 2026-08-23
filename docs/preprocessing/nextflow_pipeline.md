# Nextflow pipeline (main.nf, nextflow.config)

Source: `src/preprocessing/pipeline/`

## Purpose

Orchestrate preprocessing with Nextflow: convert DICOM→NIfTI in parallel and
apply SPM12 slice-time correction, with caching (`-resume`) and Docker-based
reproducibility. The pipeline reuses the exact logic of the original scripts.

## main.nf

Entry point. Enables DSL2 and defines params:

| Param | Default |
|---|---|
| `input_dir` | `$projectDir/../../../data/ADNI` (repo-root `data/ADNI`) |
| `output_dir` | `$projectDir/../../../data/ADNI_NIFTI` |

### Channel construction

```
Channel.fromPath("${params.input_dir}/**/*.dcm", checkIfExists: true)
    | map { it.parent }                  # series directory of each .dcm
    | unique                             # one element per unique series dir
    | map { dcm_dir ->
        subject_id = dcm_dir.parent.parent.parent.name   # 3 levels up
        [ dcm_dir, subject_id ]
      }
```

- `checkIfExists: true` fails fast if the input directory is missing/wrong.
- `subject_id` extraction matches `conversion2nii.bash`'s `awk NF-3`.

### Workflow

```
reads ──► CONVERT_DICOM        (emits nifti: [nii, subject_id])
reads ──► DETECT_SLICE_ORDER   (emits timing: [slice_order, tr, subject_id])

CONVERT_DICOM.out.nifti
    | join(DETECT_SLICE_ORDER.out.timing, by: [1, 2])   # pair by subject_id
    | SLICE_TIMING
```

- `join` (not `combine`) is used so each scan's NIfTI is paired 1:1 with its own
  timing files via `subject_id`; `combine` would produce a cross-product.
- `by: [1, 2]` selects the tuple index that holds `subject_id` in each channel
  (nifti index 1; timing index 2).

## nextflow.config

| Setting | Value / note |
|---|---|
| `params` | `input_dir`, `output_dir` (see above) |
| `docker.enabled` | `true` |
| `process.container` | `xnat/dcm2niix:latest` (default for all) |
| `errorStrategy` / `maxRetries` | `retry` / `3` |
| `executor.queueSize` | `1` (limit SPM concurrency on the 14 GB build host) |
| `CONVERT_DICOM` | cpus 1, memory 2 GB |
| `DETECT_SLICE_ORDER` | container `stgt/slice-detect:latest`, cpus 1, memory 1 GB |
| `SLICE_TIMING` | container `ghcr.io/spm/spm-docker:docker-matlab`, cpus 2, memory 4 GB |
| `REALIGN` / `NORMALIZE` / `SMOOTH` | container `ghcr.io/spm/spm-docker:docker-matlab`, cpus 4, memory 6 GB |

## Run

```
nextflow run src/preprocessing/pipeline/main.nf -resume
```

## Caveats

- Requires Docker; first run pulls three images (the SPM one is multi-GB).
- The per-process `queueSize` directive is ignored on the Nextflow 26 local
  executor; concurrency is controlled globally via `executor.queueSize`.
- Verified end-to-end on a 3-subject smoke test (0 failed tasks); see
  `../../report/midterm_2ndcheckpoint_report.tex`. Update the default
  `input_dir` (`data/ADNI`) to `data/ADNI_data` for the real cohort.
