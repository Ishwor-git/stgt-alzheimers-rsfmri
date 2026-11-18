# Backend (FastAPI)

REST API in `app/backend/` that stores preprocessed scans, runs the trained
STGT model with GB-IG explanations, and serves results and PDF reports to the
dashboard (`docs/frontend/main.md`). **Research prototype only: no response is
a medical diagnosis.** Every prediction, report and `/api/health` response
carries the project disclaimer (`stgt_common/constants/disclaimer.py`).

Phase 1 accepts **preprocessed** `.npz` scans (ROI time series + TR). Raw
DICOM upload with preprocessing orchestration (phase 2) is not implemented.

## Run it

```bash
# repo root, stgt conda env
uvicorn app.backend.main:app --reload        # http://localhost:8000, docs at /docs
```

Without a checkpoint the server still starts; prediction requests return 503
until `outputs/stgt_best_model.pt` (or `STGT_CHECKPOINT_PATH`) exists.

## Settings (`app/backend/settings.py`)

Override with environment variables prefixed `STGT_` or a `.env` file in the
working directory (never committed).

| Setting | Default | Meaning |
|---|---|---|
| `STGT_STORAGE_DIR` | `app/backend/storage/` | uploads, reports and the SQLite DB (never committed) |
| `STGT_DATABASE_URL` | empty → SQLite in storage dir | any SQLAlchemy URL (e.g. PostgreSQL) |
| `STGT_CHECKPOINT_PATH` | `outputs/stgt_best_model.pt` | trained model |
| `STGT_RESOURCES_DIR` | `src/preprocessing/pipeline/resources` | atlas label tables and centroids |
| `STGT_DEVICE` | `auto` | `cpu`, `cuda` or `auto` |
| `STGT_MAX_UPLOAD_MB` | `50` | upload size limit (413 above it) |
| `STGT_CORS_ORIGINS` | `["http://localhost:5173"]` | allowed browser origins |
| `STGT_GBIG_STEPS` / `STGT_GBIG_BATCH_STEPS` | `32` / `8` | GB-IG integration steps / steps per batch |

Fixed validation limits (not settings) are in `app/common/constants/upload.py`.

## Endpoints (all under `/api`)

| Method & path | Returns | Errors |
|---|---|---|
| `GET /health` | status, model loaded + version, graph settings, disclaimer | |
| `GET /atlas` | 216 ROIs: index, label, hemisphere, network, MNI centroid | |
| `POST /scans` (multipart `file`, optional `subject_label`) | 201, the scan + ids of earlier identical uploads | 413 too large, 422 invalid file or label |
| `GET /scans?limit&offset` | scans, newest first | |
| `GET /scans/{id}` | one scan | 404 |
| `POST /scans/{id}/predictions` | 202, a `queued` prediction | 404, 409 ROI count ≠ model, 503 no model |
| `GET /scans/{id}/predictions` | that scan's predictions | 404 |
| `GET /predictions/{id}` | status, probabilities, predicted/explained class, report summary | 404 |
| `GET /predictions/{id}/explanation` | full importance maps (ROI, window, ROI × window) | 404, 409 not done |
| `GET /predictions/{id}/report.pdf` | PDF report (built once, then cached) | 404, 409 not done |

Response models are typed Pydantic schemas in `app/backend/schemas/`
(one class per file; the report summary in `schemas/report_summary/`).

## Data flow

```
POST /scans ── upload_validation ──▶ scan_storage ──▶ uploads/<uuid>.npz + Scan row
POST /scans/{id}/predictions ──▶ Prediction(queued) ──BackgroundTasks──▶ prediction_runner
    running ─▶ model_service: graph sequence (sliding windows, resampled TR)
               ─▶ STGT forward ─▶ GB-IG ─▶ importance maps + explanation report
    ─▶ done (results stored on the row) | failed (error message)
GET /predictions/{id}/report.pdf ──▶ pdf_report (reportlab) ──▶ reports/<uuid>.pdf + Report row
```

- **Upload validation** (`services/upload_validation.py`): extension, size,
  decompressed size (zip-bomb guard), exactly the keys `roi_timeseries` and
  `tr`, parsed with `np.load(allow_pickle=False)` only (**never** `torch.load`
  or pickle), 2-D finite float array with the expected ROI count, no constant
  ROI, plausible TR, enough volumes for at least one window.
- **Duplicates:** scans are hashed by array content; an identical re-upload is
  stored again and the response lists the earlier ids.
- **Subject labels** are optional pseudonymous IDs (`^[A-Za-z0-9_.-]{1,64}$`,
  e.g. an ADNI RID); no names or other PHI.
- **Prediction jobs** run in-process, one at a time (GB-IG memory). Jobs that
  were queued/running when the server stopped are marked `failed` at startup.
- **Model service** (`services/model_service.py`) loads the checkpoint once,
  takes window/stride/TR settings from it, and versions the model by a hash of
  the checkpoint file.

## Database (`app/backend/db/`)

SQLAlchemy 2, SQLite by default. Tables are created at startup.

| Table | Holds |
|---|---|
| `atlas_rois` | Schaefer-200 + Tian S1 reference data (seeded from `resources_dir`) |
| `scans` | file path, content sha256, ROIs, volumes, TR, duration, optional subject label |
| `predictions` | status, error, probabilities, classes, explanation JSON, completeness error, model version, timestamps |
| `reports` | generated PDF path per prediction |

## OpenAPI and the frontend types

`python -m app.backend.export_openapi app/frontend/src/api/openapi.json`
writes the schema without starting a server (sorted, deterministic). The
frontend generates its TypeScript types from it (`npm run gen:api`).
`tests/app/backend/test_export_openapi.py` fails when the committed copy is
out of date, so change schemas → re-run `gen:api` → commit both.

## Tests

```bash
pytest tests/app/backend
```

The tests use FastAPI's `TestClient`, a temporary storage dir and a tiny
synthetic checkpoint (clearly meaningless, only for wiring) and cover
validation, storage, the prediction lifecycle, the explanation and PDF
endpoints, schemas and the OpenAPI export.

## Guardrails in code

- Disclaimer on every prediction/report; PDF shows it on page 1 and in every
  page footer; wording never presents output as a diagnosis.
- No pickle/torch loading of user files; size and decompression limits before
  parsing.
- `app/backend/storage/` and `.env` are git-ignored.
