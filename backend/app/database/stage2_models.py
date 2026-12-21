"""Stage 2 SQLAlchemy models: Staging layer, Normalized measurements & Regulatory benchmarks."""

from __future__ import annotations

from datetime import datetime, timezone
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from backend.app.database.base import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class IngestionRun(Base):
    """Tracks every file import attempt with SHA-256 idempotency and structured counts."""

    __tablename__ = "ingestion_runs"

    id = Column(Integer, primary_key=True, index=True)
    dataset_code = Column(String(64), nullable=False, index=True)
    source_filename = Column(String(255), nullable=False)
    source_path = Column(String(512), nullable=False)
    file_sha256 = Column(String(64), nullable=False, index=True)
    sheet_name = Column(String(128), nullable=False, default="default")
    provenance_class = Column(String(64), nullable=False)
    coagulant_family = Column(String(64), nullable=False)
    filtration_technology = Column(String(64), nullable=False)
    status = Column(String(32), nullable=False, default="COMPLETED")
    total_rows = Column(Integer, nullable=False, default=0)
    accepted_rows = Column(Integer, nullable=False, default=0)
    warning_rows = Column(Integer, nullable=False, default=0)
    error_rows = Column(Integer, nullable=False, default=0)
    validation_report_json = Column(Text, nullable=False, default="{}")
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    __table_args__ = (
        UniqueConstraint("dataset_code", "file_sha256", "sheet_name", name="uq_ingestion_file_sheet_sha256"),
    )

    staging_rows = relationship("StagingMeasurement", back_populates="run", cascade="all, delete-orphan")


class StagingMeasurement(Base):
    """Raw-faithful staging records preserving row number, raw payload, and row-level validation status."""

    __tablename__ = "staging_measurements"

    id = Column(Integer, primary_key=True, index=True)
    ingestion_run_id = Column(Integer, ForeignKey("ingestion_runs.id", ondelete="CASCADE"), nullable=False, index=True)
    dataset_code = Column(String(64), nullable=False, index=True)
    sheet_name = Column(String(128), nullable=False)
    source_row_number = Column(Integer, nullable=False)
    row_sha256 = Column(String(64), nullable=False, index=True)
    validation_status = Column(String(32), nullable=False)  # ACCEPTED | WARNING | ERROR
    validation_messages_json = Column(Text, nullable=False, default="[]")
    raw_payload_json = Column(Text, nullable=False)
    ingested_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    run = relationship("IngestionRun", back_populates="staging_rows")


class NormalizedMeasurement(Base):
    """Canonical measurements with explicit eligibility isolation for ACCEPTED vs WARNING rows."""

    __tablename__ = "normalized_measurements"

    id = Column(Integer, primary_key=True, index=True)
    ingestion_run_id = Column(Integer, ForeignKey("ingestion_runs.id", ondelete="CASCADE"), nullable=False, index=True)
    staging_id = Column(Integer, ForeignKey("staging_measurements.id", ondelete="CASCADE"), nullable=False, unique=True)
    dataset_code = Column(String(64), nullable=False, index=True)
    station_id = Column(String(128), nullable=False, default="default_plant", index=True)
    provenance_class = Column(String(64), nullable=False, index=True)
    coagulant_family = Column(String(64), nullable=False, index=True)
    filtration_technology = Column(String(64), nullable=False, index=True)
    measurement_date = Column(String(32), nullable=True, index=True)
    source_row_number = Column(Integer, nullable=False)
    row_sha256 = Column(String(64), nullable=False, unique=True)

    raw_temperature_c = Column(Float, nullable=True)
    flow_rate_m3_d = Column(Float, nullable=True)
    raw_turbidity_ntu = Column(Float, nullable=True)
    raw_ph = Column(Float, nullable=True)
    raw_ammonia_n_mg_l = Column(Float, nullable=True)
    raw_tds_mg_l = Column(Float, nullable=True)
    raw_alkalinity_mg_l = Column(Float, nullable=True)
    raw_conductivity_us_cm = Column(Float, nullable=True)

    coagulant_dose_mg_l = Column(Float, nullable=True)
    pre_ozonation_mg_l = Column(Float, nullable=True)
    jar_mixing_speed_rpm = Column(Float, nullable=True)
    jar_mixing_time_s = Column(Float, nullable=True)
    jar_settling_time_min = Column(Float, nullable=True)
    trial_replicate = Column(Integer, nullable=True)

    clarified_turbidity_ntu = Column(Float, nullable=True)
    filtered_turbidity_ntu = Column(Float, nullable=True)
    final_turbidity_ntu = Column(Float, nullable=True)
    final_ph = Column(Float, nullable=True)
    final_tds_mg_l = Column(Float, nullable=True)
    final_alkalinity_mg_l = Column(Float, nullable=True)
    final_conductivity_us_cm = Column(Float, nullable=True)
    residual_aluminum_mg_l = Column(Float, nullable=True)
    free_chlorine_mg_l = Column(Float, nullable=True)

    units_metadata_json = Column(Text, nullable=False, default="{}")
    quality_flag = Column(String(32), nullable=False, default="CLEAN")  # CLEAN | OUT_OF_RANGE_WARNING
    # Explicit downstream eligibility policy:
    # - ACCEPTED -> ELIGIBLE (is_default_eligible=True)
    # - WARNING  -> EXCLUDED_WARNING_UNAPPROVED (is_default_eligible=False; requires explicit approval)
    # - ERROR    -> Never inserted into NormalizedMeasurement
    eligibility_status = Column(String(40), nullable=False, default="ELIGIBLE", index=True)
    is_default_eligible = Column(Boolean, nullable=False, default=True, index=True)
    warning_approved_by = Column(String(128), nullable=True)
    warning_approval_note = Column(Text, nullable=True)
    ingested_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)


class RegulatoryBenchmark(Base):
    """Versioned regulatory limits with strict compliance-enablement gating."""

    __tablename__ = "regulatory_benchmarks"

    id = Column(Integer, primary_key=True, index=True)
    standard_code = Column(String(64), nullable=False, index=True)
    is_active_default = Column(Boolean, nullable=False, default=False)
    is_compliance_enabled = Column(Boolean, nullable=False, default=False, index=True)
    effective_date = Column(String(32), nullable=False)
    parameter_code = Column(String(64), nullable=False, index=True)
    parameter_name_en = Column(String(128), nullable=False)
    parameter_name_ar = Column(String(128), nullable=False)
    category = Column(String(64), nullable=False)
    unit = Column(String(32), nullable=False)
    min_limit = Column(Float, nullable=True)
    max_limit = Column(Float, nullable=True)
    sampling_context = Column(String(255), nullable=False)
    monitoring_frequency = Column(String(255), nullable=False)
    source_citation = Column(String(255), nullable=False)
    validation_status = Column(String(64), nullable=False)

    __table_args__ = (
        UniqueConstraint("standard_code", "parameter_code", "sampling_context", name="uq_reg_standard_param_context"),
    )