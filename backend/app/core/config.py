"""Centralized Pydantic v2 configuration for AquaPlan."""

from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    """Environment-configurable application settings."""

    model_config = SettingsConfigDict(
        env_prefix="AQUAPLAN_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "AquaPlan"
    app_version: str = "0.1.0"
    stage: str = "stage_1_foundation"
    environment: str = Field(default="development", pattern="^(development|production|test)$")
    api_v1_prefix: str = "/api/v1"

    host: str = "127.0.0.1"
    port: int = 8000

    cors_origins: List[str] = Field(
        default_factory=lambda: ["http://127.0.0.1:5173", "http://localhost:5173"]
    )

    storage_root: Path = PROJECT_ROOT / "storage"
    models_root: Path = PROJECT_ROOT / "models"
    data_root: Path = PROJECT_ROOT / "data"
    frontend_dist_dir: Path = PROJECT_ROOT / "frontend" / "dist"

    @field_validator("host")
    @classmethod
    def enforce_loopback_host(cls, value: str) -> str:
        """Restrict binding to local loopback by default."""
        if value not in {"127.0.0.1", "localhost", "::1"}:
            raise ValueError("Host must bind to loopback (127.0.0.1).")
        return value

    @property
    def db_dir(self) -> Path:
        return self.storage_root / "db"

    @property
    def uploads_dir(self) -> Path:
        return self.storage_root / "uploads"

    @property
    def reports_dir(self) -> Path:
        return self.storage_root / "reports"

    @property
    def logs_dir(self) -> Path:
        return self.storage_root / "logs"

    @property
    def sqlite_path(self) -> Path:
        return self.db_dir / "aquaplan.db"

    @property
    def database_url(self) -> str:
        return f"sqlite:///{self.sqlite_path.as_posix()}"


@lru_cache
def get_settings() -> Settings:
    """Return cached Settings instance."""
    return Settings()