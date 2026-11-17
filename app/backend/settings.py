"""
Backend settings
-----------------
Tunable, environment-specific values. Override any field with an
environment variable prefixed STGT_ (e.g. STGT_DEVICE=cuda) or a .env file
in the working directory. Paths are anchored to the repository root, so the
server can be started from any directory.

Fixed validation rules (accepted npz keys, plausible TR range) are not
settings; they live in src/common/constants.py.
"""

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="STGT_", env_file=".env", extra="ignore")

    storage_dir: Path = REPO_ROOT / "app" / "backend" / "storage"   # uploads/, reports/, stgt.db
    database_url: str = ""                                          # empty -> SQLite in storage_dir
    checkpoint_path: Path = REPO_ROOT / "outputs" / "stgt_best_model.pt"
    resources_dir: Path = REPO_ROOT / "src" / "preprocessing" / "pipeline" / "resources"
    device: str = "auto"                                            # "auto" -> cuda if available
    max_upload_mb: int = 50
    cors_origins: list[str] = ["http://localhost:5173"]             # Vite/React dev server
    gbig_steps: int = 32
    gbig_batch_steps: int = 8

    @property
    def sqlalchemy_url(self) -> str:
        return self.database_url or f"sqlite:///{self.storage_dir / 'stgt.db'}"

    @property
    def uploads_dir(self) -> Path:
        return self.storage_dir / "uploads"

    @property
    def reports_dir(self) -> Path:
        return self.storage_dir / "reports"


@lru_cache
def get_settings() -> Settings:
    """Single shared instance; tests override it via FastAPI dependency overrides."""
    return Settings()
