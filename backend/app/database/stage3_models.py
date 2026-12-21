"""Stage 3 SQLAlchemy models: Traceable water sample submissions & versioned assessment reports."""

from __future__ import annotations

from datetime import datetime, timezone
from sqlalchemy import Column, DateTime, Integer, String, Text

from backend.app.database.base import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class AssessmentSampleRecord(Base):
    """Persists submitted or Stage-2-linked water samples for traceable assessment."""

    __tablename__ = "assessment_samples"

    id = Column(Integer, primary_key=True, index=True)
    sample_code = Column(String(64), nullable=False, unique=True, index=True)
    source_type = Column(String(32), nullable=False)  # user_entered | stage2_normalized
    source_reference = Column(String(255), nullable=False)
    station_id = Column(String(128), nullable=False, default="unspecified_station")
    sampling_point = Column(String(64), nullable=False)
    sampling_timestamp = Column(String(64), nullable=True)
    provenance_class = Column(String(64), nullable=False)
    coagulant_family = Column(String(64), nullable=False, default="not_applicable")
    filtration_technology = Column(String(64), nullable=False, default="not_applicable")
    raw_measurements_json = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)


class AssessmentReportRecord(Base):
    """Persists deterministic, versioned Stage 3 assessment reports."""

    __tablename__ = "assessment_reports"

    id = Column(Integer, primary_key=True, index=True)
    report_id = Column(String(64), nullable=False, unique=True, index=True)
    sample_code = Column(String(64), nullable=False, index=True)
    engine_version = Column(String(32), nullable=False, default="stage3-v1.0.0")
    regulatory_profile = Column(String(64), nullable=False, default="EGY_DECREE_182_2025")
    assessment_state = Column(String(32), nullable=False)  # ASSESSED | PARTIALLY_ASSESSED | INSUFFICIENT_DATA | OUT_OF_DOMAIN
    report_payload_json = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)