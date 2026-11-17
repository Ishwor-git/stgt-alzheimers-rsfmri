"""Service status: database reachable, model loaded, graph settings in use."""

from fastapi import APIRouter, Depends, Request
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from ..db.session import get_db
from ..schemas.health_out import HealthOut

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthOut)
def get_health(request: Request, db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
        database_ok = True
    except SQLAlchemyError:
        database_ok = False
    service = request.app.state.model_service
    return HealthOut(status="ok" if database_ok else "degraded", database_ok=database_ok,
                     model_loaded=service is not None,
                     model_version=service.version if service else None,
                     graph_settings=request.app.state.graph_settings)
