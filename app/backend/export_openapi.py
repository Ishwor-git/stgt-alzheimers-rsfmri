"""
Export the OpenAPI schema
--------------------------
Writes the API schema the React frontend generates its TypeScript types from.
Builds the app without starting it: no database, model or server is touched.

Run from the repo root:
    python -m app.backend.export_openapi app/frontend/src/api/openapi.json
(the frontend's `npm run gen:api` does this, then runs openapi-typescript).
"""

import json
import sys
from pathlib import Path

from .main import create_app


def openapi_json() -> str:
    """Schema as stable, diff-friendly JSON (sorted keys, trailing newline)."""
    return json.dumps(create_app().openapi(), indent=2, sort_keys=True, ensure_ascii=False) + "\n"


def main(argv=None):
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 1:
        raise SystemExit("usage: python -m app.backend.export_openapi <output.json>")
    out = Path(args[0])
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(openapi_json(), encoding="utf-8")


if __name__ == "__main__":
    main()
