# STGT: Spatiotemporal Graph Transformer for Early Alzheimer's Disease Detection

A research prototype that models the brain as a dynamic graph over time to
classify subjects as AD / MCI / NC from resting-state fMRI, with clinically
interpretable attributions (region, edge, time-window). This is a research
prototype only, not a diagnostic tool.

## Team
Ankoor Mahendru, Biraj Rijal, Ishwor Raj Pokhrel, Rohan Chauhan

## Repository layout
- `src/preprocessing/` — DICOM→NIfTI conversion, slice-time inspection tools, and the Nextflow pipeline
- `src/model/` — dynamic graph construction, STGT model, explainability, training
- `report/` — project reports and documentation

## Preprocessing
DICOM data (under `data/ADNI`) is converted to NIfTI with `dcm2niix`
(`-z y -b y -ba y`, output `{subject}_rest.nii.gz` + `.json`) per scan, then
slice-time corrected with SPM12 (slice acquisition order auto-detected from the
DICOM headers).

## Run the preprocessing pipeline
```
nextflow run src/preprocessing/pipeline/main.nf -resume
```
Input: `data/ADNI`  ·  Output: `data/ADNI_NIFTI/{subject}/`
(Docker images `nipy/dcm2niix`, `nipy/nipype`, `spm/spm12:standalone` are
required; `-resume` skips completed scans.)

## Status
DICOM→NIfTI conversion and slice-time correction are implemented. Remaining
stages — motion correction, functional-connectivity graph construction, STGT
model, explainability, benchmarking, and the web platform — are pending.