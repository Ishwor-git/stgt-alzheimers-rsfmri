# CONVERT_DICOM (convert_dicom.nf)

Source: `src/preprocessing/pipeline/modules/convert_dicom.nf`

## Purpose

Per-scan DICOM→NIfTI conversion. Reproduces the `dcm2niix` invocation from
`conversion2nii.bash` (same flags) as a Nextflow process running **one scan
series per process instance**, enabling subject-level parallelism and `-resume`.

## Data flow

```
input:  dcm_dir (series dir with *.dcm), subject_id
output: <subject>_rest.nii.gz  →  data/ADNI_NIFTI/<subject>/   (publishDir)
        <subject>_rest.json    (optional sidecar)
```

## Process declaration

- `tag { subject_id }` — readable per-process log lines.
- `publishDir "$params.output_dir/${subject_id}", mode: 'copy', overwrite: true`
  — copies outputs to `data/ADNI_NIFTI/<subject>/`.

## Inputs

| Input | Type | Meaning |
|---|---|---|
| `dcm_dir` | `path` | scan series directory (from the main.nf channel) |
| `subject_id` | `val` | subject ID, e.g. `000_S_0001` |

## Outputs

| Output | Type | Meaning |
|---|---|---|
| `<subject>_rest.nii.gz` | `path`, emit `nifti` | converted 4D fMRI |
| `<subject>_rest.json` | `path`, emit `json`, `optional: true` | dcm2niix sidecar (TR etc.) |

## Script

```
dcm2niix \
    -z y \              # gzip
    -b y \              # json sidecar
    -ba y \             # BIDS anonymize
    -f "<subject>_rest" \  # filename template
    -o . \              # write into the workdir
    "<dcm_dir>"
```

## Dependencies / container

- Container `nipy/dcm2niix:latest` (set in `nextflow.config`).
- Flags identical to the original bash script; outputs land in the Nextflow
  workdir and are published by `publishDir`.

## Caveats

- Fixed basename per subject → multiple series of one subject collide in the
  output dir (same behaviour as the original loop, now run in parallel).
- Container + flags not yet validated against real ADNI data.
