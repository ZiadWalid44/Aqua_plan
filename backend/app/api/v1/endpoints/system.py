"""System health and runtime configuration endpoints."""

from fastapi import APIRouter, Depends, Request
from sqlalchemy import text
from sqlalchemy.orm import Session

from backend.app.core.config import Settings, get_settings
from backend.app.database.base import get_db
from backend.app.infrastructure.storage import StorageManager
from backend.app.schemas.system import AppConfigResponse, HealthResponse, StorageBucketStatus

router = APIRouter(tags=["system"])


def resolve_settings(request: Request) -> Settings:
    return getattr(request.app.state, "settings", None) or get_settings()


@router.get("/health", response_model=HealthResponse)
def get_health(
    request: Request,
    db: Session = Depends(get_db),
) -> HealthResponse:
    """Verify API readiness, SQLite connectivity, storage writability, and static bundle status."""
    settings = resolve_settings(request)
    db_ok = False
    try:
        db.execute(text("SELECT 1"))
        db_ok = True
    except Exception:
        db_ok = False

    storage = StorageManager(settings)
    storage.ensure_directories()
    bucket_health = {
        name: StorageBucketStatus(**status)
        for name, status in storage.check_health().items()
    }

    all_storage_ok = all(b.available and b.writable for b in bucket_health.values())
    frontend_ready = (settings.frontend_dist_dir / "index.html").is_file()
    overall = "ok" if (db_ok and all_storage_ok) else "degraded"

    return HealthResponse(
        status=overall,
        app_name=settings.app_name,
        version=settings.app_version,
        stage=settings.stage,
        database_connected=db_ok,
        storage=bucket_health,
        frontend_build_available=frontend_ready,
    )


@router.get("/config", response_model=AppConfigResponse)
def get_config(request: Request) -> AppConfigResponse:
    """Expose safe runtime configuration and module readiness states."""
    settings = resolve_settings(request)
    return AppConfigResponse(
        app_name=settings.app_name,
        version=settings.app_version,
        stage=settings.stage,
        environment=settings.environment,
        api_v1_prefix=settings.api_v1_prefix,
        supported_languages=["ar", "en"],
        default_language="ar",
        offline_runtime=True,
        modules={
            "foundation": "active",
            "data_ingestion": "planned",
            "water_quality_intelligence": "planned",
            "ai_prediction": "planned",
            "constrained_optimization": "planned",
            "treatment_simulation": "planned",
            "pdf_reporting": "planned",
        },
    )
from sqlalchemy import func
from backend.app.database.stage2_models import IngestionRun, NormalizedMeasurement, RegulatoryBenchmark
from backend.app.database.stage3_models import AssessmentReportRecord, AssessmentSampleRecord
from backend.app.database.stage5_models import ForecastAuditRecord


@router.get("/overview-stats")
def get_overview_stats(db: Session = Depends(get_db)) -> dict[str, Any]:
    """Return real persisted counts from SQLite for the Overview engineering dashboard."""
    ingested_datasets = db.query(func.count(IngestionRun.id)).scalar() or 0
    normalized_records = db.query(func.count(NormalizedMeasurement.id)).scalar() or 0
    regulatory_rules = db.query(func.count(RegulatoryBenchmark.id)).scalar() or 0
    assessed_samples = db.query(func.count(AssessmentSampleRecord.id)).scalar() or 0
    assessment_reports = db.query(func.count(AssessmentReportRecord.id)).scalar() or 0
    forecast_runs = db.query(func.count(ForecastAuditRecord.id)).scalar() or 0

    latest_forecast = (
        db.query(ForecastAuditRecord)
        .order_by(ForecastAuditRecord.id.desc())
        .first()
    )

    return {
        "counts": {
            "ingested_datasets": int(ingested_datasets),
            "normalized_records": int(normalized_records),
            "regulatory_benchmarks": int(regulatory_rules),
            "assessed_samples": int(assessed_samples),
            "assessment_reports": int(assessment_reports),
            "forecast_runs": int(forecast_runs),
        },
        "latest_forecast": {
            "forecast_id": latest_forecast.forecast_id,
            "prediction_value": latest_forecast.prediction_value,
            "horizon_days": latest_forecast.horizon_days,
            "method_key": latest_forecast.method_key,
        } if latest_forecast else None,
        "treatment_train_stages": [
            {"id": "intake", "order": 1, "status": "monitored"},
            {"id": "coagulation", "order": 2, "status": "ai_assisted"},
            {"id": "flocculation", "order": 3, "status": "monitored"},
            {"id": "sedimentation", "order": 4, "status": "monitored"},
            {"id": "filtration", "order": 5, "status": "monitored"},
            {"id": "disinfection", "order": 6, "status": "regulated"},
        ],
    }

