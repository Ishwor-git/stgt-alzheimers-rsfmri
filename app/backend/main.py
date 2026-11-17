"""
FastAPI application
--------------------
Run from the repo root:  uvicorn app.backend.main:app --reload
Research prototype only: outputs are never a medical diagnosis.
"""

import logging
from contextlib import asynccontextmanager
from dataclasses import asdict

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.inference.checkpoint import graph_settings
from src.training.config import TrainConfig
from stgt_common.constants.disclaimer import DISCLAIMER

from .db.session import init_db
from .routers import atlas, health, predictions, scans
from .services.atlas_seed import seed_atlas
from .services.model_service import ModelService
from .services.prediction_runner import fail_interrupted
from .settings import get_settings

logger = logging.getLogger(__name__)


def load_model_service(settings):
    """ModelService, or None when no checkpoint exists (predictions then return 503)."""
    if not settings.checkpoint_path.exists():
        logger.warning("No checkpoint at %s: predictions are disabled until a trained "
                       "model is provided", settings.checkpoint_path)
        return None
    return ModelService(settings.checkpoint_path, settings.resources_dir, settings.device,
                        settings.gbig_steps, settings.gbig_batch_steps)


def create_app(settings=None, model_service_loader=load_model_service):
    settings = settings or get_settings()

    @asynccontextmanager
    async def lifespan(app):
        app.state.session_factory = init_db(settings)
        with app.state.session_factory() as db:
            seed_atlas(db, settings.resources_dir)
            interrupted = fail_interrupted(db)
        if interrupted:
            logger.warning("Marked %d interrupted prediction(s) as failed", interrupted)
        service = model_service_loader(settings)
        app.state.model_service = service
        app.state.graph_settings = (service.graph_settings if service
                                    else graph_settings(asdict(TrainConfig())))
        yield
        app.state.session_factory.kw["bind"].dispose()

    app = FastAPI(title="STGT research prototype API", version="0.1.0",
                  description=DISCLAIMER, lifespan=lifespan)
    app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins,
                       allow_methods=["GET", "POST"], allow_headers=["*"])
    app.dependency_overrides[get_settings] = lambda: settings
    for module in (health, atlas, scans, predictions):
        app.include_router(module.router, prefix="/api")
    return app


app = create_app()
