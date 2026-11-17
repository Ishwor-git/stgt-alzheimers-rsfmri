"""Timestamp helpers for response schemas."""

from datetime import timezone


def as_utc(value):
    """SQLite drops tzinfo; every stored timestamp is UTC, so mark it as such."""
    if value is None:
        return None
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
