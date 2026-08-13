# STGT: Spatiotemporal Graph Transformer for Early Alzheimer's Disease Detection

A research prototype that models the brain as a dynamic graph over time to
classify subjects as AD / MCI / NC from resting-state fMRI, with clinically
interpretable attributions (region, edge, time-window). This is a research
prototype only, not a diagnostic tool.

## Team
Ankoor Mahendru, Biraj Rijal, Ishwor Raj Pokhrel, Rohan Chauhan

## Repository layout
- `src/preprocessing/` — DICOM→NIfTI conversion script and slice-time inspection tools
- `pipeline/` — Nextflow pipeline wrapping the preprocessing (currently conversion only)
- `report/` — project reports and documentation

## Preprocessing
DICOM data (under `data/ADNI`) is converted to NIfTI with `dcm2niix`
(`-z y -b y -ba y`, output `{subject}_rest.nii.gz` + `.json`) per scan,
either via the original script or the Nextflow pipeline.

## Run the conversion pipeline
```
nextflow run pipeline/main.nf -resume
```
Input: `data/ADNI`  ·  Output: `data/ADNI_NIFTI/{subject}/`
(Docker with `nipy/dcm2niix` is required; `-resume` skips completed scans.)

## Status
DICOM→NIfTI conversion is implemented. Remaining stages — slice-time
correction, functional-connectivity graph construction, STGT model,
explainability, benchmarking, and the web platform — are pending.
