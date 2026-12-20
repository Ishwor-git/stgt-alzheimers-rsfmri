# STGT: Spatiotemporal Graph Transformer for rs-fMRI

Classifies resting-state fMRI scans as Alzheimer's disease (AD), mild cognitive
impairment (MCI) or normal control (NC), and shows which brain regions,
connections and time windows influenced each prediction.

> **Research prototype only.** This is not a diagnostic tool, and its outputs must
> not be used for medical decisions.

![Prediction page of the web dashboard](report/main/src/images/figures/web_prediction.png)

*The dashboard with a demonstration model and scan made from artificial data. The
result has no medical meaning.*

## How it works

Most methods average brain connectivity over the whole scan. This project models
the brain as a sequence of graphs, so that changes during the scan are kept.

```mermaid
flowchart LR
    A[rs-fMRI scan] --> B[Preprocessing<br/>SPM12, Nextflow]
    B --> C[216 regional<br/>signals]
    C --> D[Graph per<br/>90 s window]
    D --> E[Spatial encoder<br/>GATv2]
    E --> F[Temporal<br/>Transformer]
    F --> G[Attention<br/>pooling]
    G --> H[NC / MCI / AD]
    H --> I[Explanation<br/>GB-IG]
    H --> J[Web dashboard<br/>and PDF report]
    I --> J
```

- **Regions:** Schaefer-200 (cortex) and Tian S1 (subcortex, including the hippocampus)
- **Training:** class-weighted cross-entropy with a graph contrastive loss (NT-Xent)
- **Explanations:** Graph-Based Integrated Gradients (GB-IG) with a completeness check

## Status and results

The pipeline, model, explanations and dashboard are implemented. A first evaluation
used 47 ADNI participants, two classes (NC and MCI/AD) and five-fold
cross-validation:

| Model | Balanced accuracy | AUC |
|---|---|---|
| Static connectivity + logistic regression | **0.667 ± 0.147** | **0.725 ± 0.163** |
| STGT, full | 0.433 ± 0.063 | 0.392 ± 0.179 |
| STGT, small | 0.425 ± 0.162 | 0.375 ± 0.226 |
| STGT, small, connectivity features | 0.483 ± 0.113 | 0.411 ± 0.115 |

**The STGT does not yet perform better than guessing (0.50) or the simple baseline.**
The sample is small, and the slice order used in preprocessing was not valid. Next
steps are corrected preprocessing, more participants, three-class training and a
comparison with ADMGCN. Details are in the [progress report](report/main/main.pdf).

The code for cross-validation, the baseline and the connectivity features is on the
branch `defence/nc-vs-ci` and not yet in `main`.

## Repository layout

| Folder | Content |
|---|---|
| `src/preprocessing/` | Nextflow pipeline, DICOM conversion and scan screening |
| `src/graph/` | Time windows, dynamic graphs and augmentation |
| `src/model/` | Spatial encoder, Temporal Transformer, pooling and classifier |
| `src/training/` | Data loading, participant-level split, losses and training loop |
| `src/explainability/` | GB-IG and the explanation report |
| `src/evaluation/`, `src/inference/` | Metrics; loading a trained model and predicting |
| `app/backend/`, `app/frontend/` | FastAPI server; React dashboard |
| `stgt_common/` | Constants shared by the model and the app |
| `tests/` | Tests, in the same folder structure as the code |
| `docs/` | [Detailed documentation](docs/README.md) |
| `report/` | Project reports |

## Setup

Requirements: Python 3.11, Node.js 22.12 or newer, and for preprocessing also Docker
and Nextflow.

```bash
git clone git@github.com:Ishwor-git/Major-project.git
cd Major-project

conda create -n stgt python=3.11
conda activate stgt
pip install -r requirements.txt     # see the notes in the file for CPU-only PyTorch

cd app/frontend && npm install
```

Run all commands below from the repository root.

## Try the dashboard without ADNI data

Train a small model on artificial signals and create an artificial scan:

```bash
mkdir -p outputs/demo

python -c "
from src.training.train import main
from src.training.config import TrainConfig
main(TrainConfig(synthetic=True, epochs=15, batch_size=2, cache_dir=None,
     split_path='outputs/demo/split.json',
     checkpoint_path='outputs/demo/demo_model.pt',
     resume_path='outputs/demo/resume.pt'))"

python -c "
import numpy as np
from src.training.config import TrainConfig
from src.training.scan_record import ScanRecord
from src.training.data_sources import synthetic_roi_timeseries
ts = synthetic_roi_timeseries(ScanRecord('demo-01', 'demo-01', 2, 3.0), TrainConfig())
np.savez_compressed('outputs/demo/demo-01.npz', roi_timeseries=ts, tr=3.0)"
```

Start the backend:

```bash
env STGT_CHECKPOINT_PATH=outputs/demo/demo_model.pt STGT_STORAGE_DIR=outputs/demo/storage \
    uvicorn app.backend.main:app --port 8000
```

Start the frontend in a second terminal:

```bash
cd app/frontend && npm run dev
```

Open http://localhost:5173, upload `outputs/demo/demo-01.npz` and run a prediction.

## Use with ADNI data

ADNI data are not included. Request access at [adni.loni.usc.edu](https://adni.loni.usc.edu)
and follow the data use agreement. Never commit scans, participant IDs or files
derived from them.

**1. Preprocess.** Place the DICOM files in
`data/ADNI/<subject>/<scan type>/<date>/<series>/`, then build the two helper images
and start the pipeline:

```bash
docker build -t stgt/slice-detect -f src/preprocessing/pipeline/docker/slice-detect.Dockerfile src/preprocessing/pipeline/docker
docker build -t stgt/parcellate   -f src/preprocessing/pipeline/docker/parcellate.Dockerfile   src/preprocessing/pipeline/docker

nextflow run src/preprocessing/pipeline/main.nf -resume
```

Each scan gives `data/ADNI_NIFTI/<subject>/roi_timeseries_filtered.npz`, with the
signals of the 216 regions and the repetition time.

> **Known problem:** the slice order cannot be read from the headers of the Philips
> scans used so far, and the pipeline does not stop when this happens. Check it
> before using the results.

**2. Train.** List the scans in `data/manifest.csv` with the columns `scan_id`, `rid`
and `label` (optionally `tr`), then run:

```bash
python -m src.training.train
```

Settings are in `src/training/config.py`. Training can be paused with Ctrl+C and
continues when the command is run again; `--fresh` starts from the beginning.

**3. Start the dashboard.** The backend loads `outputs/stgt_best_model.pt` by default:

```bash
uvicorn app.backend.main:app --port 8000
```

Other settings can be changed with `STGT_` environment variables
(`app/backend/settings.py`).

## Tests

The tests use artificial data only.

```bash
pytest                              # Python
cd app/frontend && npm test         # frontend
```

## Team

Ankoor Mahendru, Biraj Rijal, Ishwor Raj Pokhrel and Rohan Chauhan

Supervisor: Er. Anup Shrestha

Major project, Department of Electronics and Computer Engineering, Thapathali
Campus, Institute of Engineering, Tribhuvan University, Nepal.

## Acknowledgements

- Data: [Alzheimer's Disease Neuroimaging Initiative (ADNI)](https://adni.loni.usc.edu)
- Schaefer atlas: Schaefer et al., *Cerebral Cortex* 28(9), 2018
- Tian S1 atlas: Tian et al., *Nature Neuroscience*, 2020
- Preprocessing: SPM12 and dcm2niix

Sources, licences and checksums of the atlas files are listed in
[the resources folder](src/preprocessing/pipeline/resources/README.md).
