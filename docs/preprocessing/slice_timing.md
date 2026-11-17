# DETECT_SLICE_ORDER & SLICE_TIMING (slice_timing.nf)

Source: `src/preprocessing/pipeline/modules/slice_timing.nf`

## Purpose

Implement slice-time correction. Two processes:

1. `DETECT_SLICE_ORDER` — auto-detect the slice acquisition order and TR from
   the DICOM headers (replicating the logic of the slice-time inspection
   scripts) instead of hardcoding a slice order.
2. `SLICE_TIMING` — run SPM12 `spm_slice_timing` on the converted 4D NIfTI using
   the detected order, writing a corrected volume with SPM prefix `a`.

## Data flow

```
DETECT_SLICE_ORDER
  input:  dcm_dir, subject_id
  output: slice_order.txt, tr.txt   (emit: timing tuple with subject_id)

SLICE_TIMING
  input:  nii (from CONVERT_DICOM), slice_order.txt, tr.txt, subject_id
  output: a<subject>_rest.nii  →  data/ADNI_NIFTI/<subject>/  (publishDir)
```

## DETECT_SLICE_ORDER

### Inputs / Outputs

| Input | Type | Meaning |
|---|---|---|
| `dcm_dir` | `path` | scan series directory |
| `subject_id` | `val` | subject ID |

| Output | Type | Meaning |
|---|---|---|
| `slice_order.txt` | `path` | space-separated 1-based slice indices in acquisition order |
| `tr.txt` | `path` | repetition time in seconds |
| tuple | `emit: timing` | `[slice_order.txt, tr.txt, subject_id]` (used by main.nf `join`) |

### Script (python + pydicom)

For every `.dcm` in the series, reads:

- `slice_number_mr` `(0x2001,0x100a)` — Philips private MR slice number
- `slice_location`, `acquisition_time`, `trigger_time`
- `TemporalPositionIdentifier` `(0020,0100)`
- `RepetitionTime` `(0018,0080)`

Logic:

1. Select volume-1 slices (`TemporalPositionIdentifier == '1'`); fall back to all
   records if not populated.
2. Sort them by `trigger_time` (acquired-earliest first).
3. `slice_order.txt` = the `slice_number_mr` values in that order; fallback to
   `1..num_slices` if the private tag is absent.
4. `tr.txt` = `RepetitionTime` converted ms→s; the scan **fails** if the tag is
   absent (no guessed TR). This TR is also used downstream by `PARCELLATE`,
   `BANDPASS` and the model.

## SLICE_TIMING

### Inputs / Outputs

| Input | Type | Meaning |
|---|---|---|
| `nii` | `path` | `<subject>_rest.nii.gz` from `CONVERT_DICOM` |
| `slice_order` | `path` | `slice_order.txt` |
| `tr` | `path` | `tr.txt` |
| `subject_id` | `val` | subject ID |

| Output | Type | Meaning |
|---|---|---|
| `a<subject>_rest.nii` | `path`, emit `nii` | slice-time corrected (SPM prefix `a`) |

### Script

1. `gunzip -f -k` the input (SPM reads uncompressed `.nii`).
2. Generate a MATLAB batch `slice_timing.m`:
   ```
   P = {'<subject>_rest.nii'};
   so = load('slice_order.txt'); so = so(:)';
   tr = load('tr.txt');
   refslice = floor(numel(so)/2) + 1;   % mid-slice reference
   spm_slice_timing(P, so, refslice, 'a');
   ```
3. `run_spm12.sh slice_timing.m` (SPM12 standalone, MCR bundled — no MATLAB
   license needed).

## Dependencies / containers

- `DETECT_SLICE_ORDER`: `nipy/nipype:latest` (python + pydicom).
- `SLICE_TIMING`: `spm/spm12:standalone`.
- Both set in `nextflow.config`; resources cpus/memory as configured there.

## Caveats

- SPM standalone image is multi-GB (slow first pull).
- `refslice` = mid-slice is a default; confirm on real data.
- Slice-order detection and the SPM batch invocation are **unverified** until run
  on real ADNI data (see `../../remaining.md`).
