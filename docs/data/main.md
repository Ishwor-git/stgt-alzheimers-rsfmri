# Data

Documentation of the dataset this project uses and the on-disk layout the rest
of the pipeline expects.

## ADNI dataset

- **Source**: Alzheimer's Disease Neuroimaging Initiative (ADNI), phases
  **ADNI-2** and **ADNI-3**, obtained through proper registered academic access.
- **Modality**: resting-state fMRI (rs-fMRI). Auxiliary sMRI / metadata / labels
  from ADNI as needed.
- **Subjects**: three diagnostic groups — **NC** (normal control), **MCI** (mild
  cognitive impairment), **AD** (Alzheimer's disease).
- **Atlas**: Schaefer-200 (cortex) + Tian S1 (subcortex, incl. hippocampus and
  amygdala) = 216 ROIs is the fixed reference atlas for all ROI-level analysis.
- **Constraints**: research prototype only; no PHI beyond what ADNI provides; no
  re-identification attempts; ADNI data-use agreements respected.

## On-disk layout (expected)

```
data/
├── ADNI/                          # raw DICOM, one directory per scan series
│   └── <subject_id>/              # e.g. 136_S_4269
│       └── Resting_State_fMRI/
│           └── <date>/
│               └── <series_id>/   # e.g. I264214  (contains *.dcm)
└── ADNI_NIFTI/                    # pipeline output
    └── <subject_id>/
        ├── <subject_id>_rest.nii.gz   # dcm2niix output (conversion)
        ├── <subject_id>_rest.json     # dcm2niix sidecar
        └── a<subject_id>_rest.nii     # slice-time corrected (SPM prefix 'a')
```

The Nextflow pipeline resolves subject IDs from the DICOM path depth
`ADNI/<subject>/<scan_type>/<date>/<series>` (3 levels above the series dir),
mirroring the original `conversion2nii.bash`.

## DICOM header findings (Philips rs-fMRI)

The slice-time inspection work (`../preprocessing/slice_time_inspection.md`)
determined that Philips stores the information needed for slice-time correction
in these DICOM tags:

| Tag | Meaning |
|---|---|
| `(0x2001,0x100a)` | Philips private "MR slice number" |
| `TriggerTime` `(0018,1060)` | per-slice acquisition trigger (ms) |
| `TemporalPositionIdentifier` `(0020,0100)` | which volume a slice belongs to |
| `SliceLocation` `(0020,1041)` | spatial slice position |
| `RepetitionTime` `(0018,0080)` | TR (used to feed SPM slice timing) |

Slice acquisition order is derived from the slices of the first volume, sorted by
`TriggerTime`.
