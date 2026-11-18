"""OpenAPI export: complete, deterministic, and the frontend's copy is current."""

import json
from pathlib import Path

from app.backend.export_openapi import main, openapi_json

REPO_ROOT = Path(__file__).resolve().parents[3]
FRONTEND_COPY = REPO_ROOT / "app" / "frontend" / "src" / "api" / "openapi.json"

ROUTES = {
    "/api/health": {"get"},
    "/api/atlas": {"get"},
    "/api/scans": {"get", "post"},
    "/api/scans/{scan_id}": {"get"},
    "/api/scans/{scan_id}/predictions": {"get", "post"},
    "/api/predictions/{prediction_id}": {"get"},
    "/api/predictions/{prediction_id}/explanation": {"get"},
    "/api/predictions/{prediction_id}/report.pdf": {"get"},
}


def test_schema_lists_every_route():
    paths = json.loads(openapi_json())["paths"]
    assert {p: set(ops) for p, ops in paths.items()} == ROUTES


def test_typed_responses_are_in_the_schema():
    schemas = json.loads(openapi_json())["components"]["schemas"]
    assert schemas["PredictionOut"]["properties"]["status"]["enum"] == ["queued", "running", "done", "failed"]
    assert "ReportSummaryOut" in schemas and "GraphSettingsOut" in schemas


def test_export_is_deterministic(tmp_path):
    out = tmp_path / "nested" / "openapi.json"
    main([str(out)])
    assert out.read_text(encoding="utf-8") == openapi_json() == openapi_json()


def test_frontend_copy_is_current():
    """Fails when the API changed without `npm run gen:api` in app/frontend."""
    assert FRONTEND_COPY.read_text(encoding="utf-8") == openapi_json()
