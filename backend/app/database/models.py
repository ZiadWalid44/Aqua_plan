"""Minimum Stage 1 persistent database entities for AquaPlan.

Extension Points for Future Stages:
- Processed measurements, water quality analysis runs, AI model registry & predictions,
  treatment simulations, optimization runs, alerts, and PDF reports will link via
  foreign keys to `datasets.id` and `threshold_profiles.id` in subsequent migrations.
"""

import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.database.base import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def generate_uuid() -> str:
    return str(uuid.uuid4())


class AppConfiguration(Base):
    """Persistent key-value application settings stored in SQLite."""

    __tablename__ = "app_configurations"

    key: Mapped[str] = mapped_column(String(128), primary_key=True)
    value_json: Mapped[Dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )


class Dataset(Base):
    """Metadata and provenance for ingested datasets (raw files reside in storage/uploads/)."""

    __tablename__ = "datasets"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    source_type: Mapped[str] = mapped_column(String(32), nullable=False)  # manual_entry | csv_upload
    provenance_label: Mapped[str] = mapped_column(String(64), nullable=False, default="unverified")
    relative_file_path: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    file_sha256: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    row_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    metadata_json: Mapped[Dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)

    raw_measurements: Mapped[List["RawMeasurement"]] = relationship(
        back_populates="dataset", cascade="all, delete-orphan"
    )


class RawMeasurement(Base):
    """Immutable raw water quality measurements as ingested."""

    __tablename__ = "raw_measurements"
    __table_args__ = (
        Index("ix_raw_measurements_dataset_param_time", "dataset_id", "parameter_code", "recorded_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    dataset_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("datasets.id", ondelete="CASCADE"), nullable=False
    )
    row_number: Mapped[int] = mapped_column(Integer, nullable=False)
    sample_point: Mapped[str] = mapped_column(String(64), nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    parameter_code: Mapped[str] = mapped_column(String(64), nullable=False)
    raw_value: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    raw_unit: Mapped[str] = mapped_column(String(32), nullable=False)
    ingested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)

    dataset: Mapped["Dataset"] = relationship(back_populates="raw_measurements")


class ThresholdProfile(Base):
    """Versioned, user-configurable physical and regulatory reference threshold profiles."""

    __tablename__ = "threshold_profiles"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    version: Mapped[str] = mapped_column(String(32), nullable=False)
    reference_source: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, index=True)
    limits_json: Mapped[Dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)


class AuditLog(Base):
    """Immutable system and operator traceability log."""

    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow, index=True)
    action_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    entity_type: Mapped[str] = mapped_column(String(64), nullable=False)
    entity_id: Mapped[str] = mapped_column(String(64), nullable=False)
    actor: Mapped[str] = mapped_column(String(64), nullable=False, default="local_operator")
    details_json: Mapped[Dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)