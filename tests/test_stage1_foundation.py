"""Stage 1 offline verification tests for backend, Alembic migrations, storage security, and SPA serving."""

from pathlib import Path
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
import pytest
from pydantic import ValidationError
from sqlalchemy import inspect

from backend.app.core.config import Settings
from backend.app.core.exceptions import AquaPlanError
from backend.app.database.base import create_sqlite_engine
from backend.app.infrastructure.storage import StorageManager
from backend.app.main import create_app


@pytest.fixture()
def test_settings(tmp_path: Path) -> Settings:
    dist_dir = tmp_path / "dist"
    (dist_dir / "assets").mkdir(parents=True)
    (dist_dir / "index.html").write_text("<!doctype html><html><body>AquaPlan</body></html>", encoding="utf-8")

    return Settings(
        environment="production",
        storage_root=tmp_path / "storage",
        models_root=tmp_path / "models",
        data_root=tmp_path / "data",
        frontend_dist_dir=dist_dir,
    )


def test_alembic_creates_stage1_tables(test_settings: Settings) -> None:
    test_settings.db_dir.mkdir(parents=True, exist_ok=True)
    backend_dir = Path(__file__).resolve().parents[1] / "backend"
    cfg = Config(str(backend_dir / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_dir / "app" / "database" / "migrations"))
    cfg.set_main_option("sqlalchemy.url", test_settings.database_url)

    command.upgrade(cfg, "head")

    inspector = inspect(create_sqlite_engine(test_settings.database_url))
    tables = set(inspector.get_table_names())
    assert {
        "app_configurations",
        "datasets",
        "raw_measurements",
        "threshold_profiles",
        "audit_logs",
    }.issubset(tables)


def test_storage_and_path_traversal_guard(test_settings: Settings) -> None:
    storage = StorageManager(test_settings)
    storage.ensure_directories()

    valid = storage.resolve_safe_path("uploads", "sample.csv")
    assert valid.is_relative_to(test_settings.uploads_dir.resolve())

    with pytest.raises(AquaPlanError) as exc:
        storage.resolve_safe_path("uploads", "../escape.txt")
    assert exc.value.code == "PATH_TRAVERSAL_BLOCKED"


def test_host_must_be_loopback() -> None:
    with pytest.raises(ValidationError):
        Settings(host="0.0.0.0")


def test_health_config_and_spa_routes(test_settings: Settings) -> None:
    app = create_app(test_settings)
    with TestClient(app) as client:
        health = client.get("/api/v1/health")
        assert health.status_code == 200
        data = health.json()
        assert data["status"] == "ok"
        assert data["database_connected"] is True
        assert data["frontend_build_available"] is True

        cfg = client.get("/api/v1/config")
        assert cfg.status_code == 200
        assert cfg.json()["offline_runtime"] is True

        spa = client.get("/settings")
        assert spa.status_code == 200
        assert "AquaPlan" in spa.text