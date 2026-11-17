"""
Backend fixtures: a minimal FastAPI app on a temporary SQLite DB with the
atlas seeded. Replaced by app.backend.main.create_app once it exists (round 8).
"""

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.backend.db.session import init_db
from app.backend.routers import atlas
from app.backend.services.atlas_seed import seed_atlas
from app.backend.settings import Settings


@pytest.fixture
def backend_settings(tmp_path):
    return Settings(storage_dir=tmp_path / "storage")


@pytest.fixture
def client(backend_settings):
    app = FastAPI()
    app.state.session_factory = init_db(backend_settings)
    with app.state.session_factory() as session:
        seed_atlas(session, backend_settings.resources_dir)
    app.include_router(atlas.router, prefix="/api")
    with TestClient(app) as c:
        yield c
