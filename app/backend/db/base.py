"""Declarative base: every ORM table inherits from Base; Base.metadata holds the schema."""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass
