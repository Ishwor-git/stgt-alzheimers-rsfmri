# conversion2nii.bash

Source: `src/preprocessing/conversion/conversion2nii.bash`

## Purpose

Convert every DICOM scan under `data/ADNI` into NIfTI with `dcm2niix`, one output
directory per subject under `data/ADNI_NIFTI`. This is the original conversion
step that the Nextflow `CONVERT_DICOM` process wraps.

## Data flow

```
data/ADNI/**/series_*/   ──►  data/ADNI_NIFTI/<subject>/<subject>_rest.nii.gz (+ .json)
   (*.dcm files)
```

## Behaviour

1. Set strict error handling (`set -euo pipefail`).
2. `find "$INPUT_DIR" -type f -name "*.dcm" -printf "%h\n" | sort -u` — collect
   each unique directory that contains DICOM files (one per scan series).
3. For each DICOM directory:
   - **Subject ID** = the path component 3 levels up from the series dir
     (`awk -F'/' '{print $(NF-3)}'`), e.g. `000_S_0001`.
   - `mkdir -p data/ADNI_NIFTI/<subject>`.
   - Run `dcm2niix`.

## dcm2niix invocation (exact flags)

```
dcm2niix -z y -b y -ba y -f "${subject}_rest" -o "$output_subject" "$dcm_dir"
```

| Flag | Meaning |
|---|---|
| `-z y` | gzip output → `.nii.gz` |
| `-b y` | write a `.json` sidecar (contains TR etc.) |
| `-ba y` | BIDS anonymization of the sidecar |
| `-f "${subject}_rest"` | output filename template `<subject>_rest` |
| `-o` | output directory |

## Parameters

Defined as constants at the top of the script:

| Variable | Default |
|---|---|
| `INPUT_DIR` | `../../data/ADNI` (relative to the script) |
| `OUTPUT_DIR` | `../../data/ADNI_NIFTI` |

## Caveats

- Relative paths are relative to the script location; running from elsewhere
  breaks them. The Nextflow pipeline uses absolute `params` instead.
- Multiple scan series of the same subject write into the same subject folder
  with a fixed basename → later series overwrite earlier ones. Preserved as-is.
- Sequential loop: one error aborts everything (`set -e`). The Nextflow wrapper
  fixes this with per-scan parallel processes + `-resume`.
