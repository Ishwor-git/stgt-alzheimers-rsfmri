"""
Database engine and sessions
-----------------------------
No engine exists at import time: init_db(settings) builds it, creates the
tables and returns a session factory, which main.py keeps on app.state.
Tests therefore get an isolated DB just by passing different settings.
"""

from fastapi import Request
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from .base import Base


def make_engine(url):
    is_sqlite = url.startswith("sqlite")
    # Background jobs use the connection pool from another thread
    connect_args = {"check_same_thread": False} if is_sqlite else {}
    engine = create_engine(url, connect_args=connect_args)

    if is_sqlite:
        # SQLite ignores foreign keys unless enabled on every connection
        @event.listens_for(engine, "connect")
        def _enable_foreign_keys(dbapi_conn, _record):
            cursor = dbapi_conn.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

    return engine


def init_db(settings):
    """Create storage folders and tables; return the session factory."""
    for folder in (settings.storage_dir, settings.uploads_dir, settings.reports_dir):
        folder.mkdir(parents=True, exist_ok=True)

    engine = make_engine(settings.sqlalchemy_url)
    from . import models  # noqa: F401  registers every table on Base.metadata
    Base.metadata.create_all(engine)
    return sessionmaker(bind=engine, expire_on_commit=False)


def get_db(request: Request):
    """FastAPI dependency: one session per request, always closed."""
    db = request.app.state.session_factory()
    try:
        yield db
    finally:
        db.close()
