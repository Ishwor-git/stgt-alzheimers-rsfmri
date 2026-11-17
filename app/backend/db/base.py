"""Declarative base: every ORM table inherits from Base; Base.metadata holds the schema."""

from datetime import datetime, timezone

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass


def utc_now():
    """Timezone-aware UTC timestamp, used as the column default for all timestamps."""
    return datetime.now(timezone.utc)
