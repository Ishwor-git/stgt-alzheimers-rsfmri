# Documentation

Detailed documentation for everything implemented in this repository.

## Components

| Directory | Covers | Entry point |
|---|---|---|
| `data/` | ADNI dataset, expected on-disk layout, DICOM header findings | [data/main.md](data/main.md) |
| `preprocessing/` | DICOM→NIfTI conversion, slice-time inspection, Nextflow pipeline | [preprocessing/main.md](preprocessing/main.md) |
| `model/` | Dynamic graph construction, STGT model (GAT + Transformer), contrastive learning, explainability, training | [model/main.md](model/main.md) |
| `evaluation/` | Benchmarking & interpretability evaluation (pending) | [evaluation/main.md](evaluation/main.md) |
| `training/` | End-to-end training workflow (pending) | [training/main.md](training/main.md) |
| `backend/` | FastAPI service: upload validation, prediction jobs, explanations, PDF reports, database | [backend/main.md](backend/main.md) |
| `frontend/` | React dashboard; how to change colours, component designs and text from config | [frontend/main.md](frontend/main.md) |

## Conventions

- Each component directory has a `main.md` (detailed overview) plus one markdown
  file per source file in that component (`<source_name>.md`).
- File docs follow a common template: purpose → data flow → functions/classes
  (signature, parameters, returns) → dependencies → usage → caveats.
- This is a research prototype. Nothing in this documentation or the code is a
  medical diagnosis.
