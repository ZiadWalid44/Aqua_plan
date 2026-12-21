"""Stage 5 SQLAlchemy model for auditable offline DS-001 forecast records."""

from __future__ import annotations

from datetime import datetime, timezone
from sqlalchemy import Column, DateTime, Float, Integer, String, Text

from backend.app.database.base import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class ForecastAuditRecord(Base):
    """Persists forecast outputs, method selection, and conformal calibration metadata for auditability."""

    __tablename__ = "forecast_audit_records"

    id = Column(Integer, primary_key=True, index=True)
    forecast_id = Column(String(64), nullable=False, unique=True, index=True)
    method_key = Column(String(64), nullable=False, index=True)
    model_id = Column(String(64), nullable=False)
    model_version = Column(String(32), nullable=False)
    horizon_days = Column(Integer, nullable=False)
    prediction_value = Column(Float, nullable=False)
    lower_bound = Column(Float, nullable=False)
    upper_bound = Column(Float, nullable=False)
    confidence_level = Column(Float, nullable=False)
    calibration_id = Column(String(64), nullable=False)
    payload_json = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
