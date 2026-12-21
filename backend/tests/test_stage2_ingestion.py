"""Stage 2 automated test suite covering integrity, validation, WARNING isolation, idempotency, and Decree 182/2025 safety."""

from __future__ import annotations

from pathlib import Path
import pandas as pd
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.app.database.base import Base
from backend.app.database.stage2_models import (
    IngestionRun,
    NormalizedMeasurement,
    RegulatoryBenchmark,
    StagingMeasurement,
)
from backend.app.services.ingestion_engine import (
    approve_warning_measurement,
    compute_sha256_bytes,
    get_compliance_enabled_benchmarks,
    ingest_dataframe,
    ingest_local_dataset_file,
    query_eligible_normalized_measurements,
    seed_egyptian_regulatory_benchmarks,
)


@pytest.fixture()
def db_session():
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    SessionLocal = sessionmaker(bind=engine)
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def test_sha256_verification_and_altered_file_detection(tmp_path: Path):
    f = tmp_path / "sample.csv"
    f.write_bytes(b"Date,Turbidity,pH\n2026-01-01,12.5,7.8\n")
    original_hash = compute_sha256_bytes(f.read_bytes())
    assert len(original_hash) == 64

    f.write_bytes(b"Date,Turbidity,pH\n2026-01-01,12.6,7.8\n")
    altered_hash = compute_sha256_bytes(f.read_bytes())
    assert altered_hash != original_hash


def test_missing_source_file_raises(db_session, tmp_path: Path):
    with pytest.raises(FileNotFoundError):
        ingest_local_dataset_file(db_session, "DS-001", tmp_path / "nonexistent.xlsx")


def test_incorrect_workbook_structure_fails_gracefully(db_session):
    bad_df = pd.DataFrame({"WrongColA": [1, 2], "WrongColB": [3, 4]})
    run = ingest_dataframe(
        db_session,
        bad_df,
        dataset_code="DS-001",
        source_filename="bad.xlsx",
        source_path="uploads/bad.xlsx",
        file_sha256="a" * 64,
        sheet_name="最终数据",
    )
    assert run.status == "FAILED"
    assert run.accepted_rows == 0
    assert run.error_rows == 2
    assert db_session.query(NormalizedMeasurement).count() == 0


def test_warning_rows_excluded_by_default_and_require_explicit_approval(db_session):
    df = pd.DataFrame([
        {
            "Date": "2021-01-01",
            "Water Temperature": 12.0,
            "Inflow": 120000,
            "Turbidity": 18.5,
            "pH": 7.8,
            "Ammonia Nitrogen": 0.2,
            "Coagulant Dosage": 45.0,
            "Pre-ozonation": 0.65,
            "Effluent Turbidity of Sedimentation Tank": 0.7,
            "Effluent Turbidity of Sand Filter": 0.11,
        },
        {
            "Date": "2021-01-01",
            "Water Temperature": 12.0,
            "Inflow": 120000,
            "Turbidity": 18.5,
            "pH": 7.8,
            "Ammonia Nitrogen": 0.2,
            "Coagulant Dosage": 45.0,
            "Pre-ozonation": 0.65,
            "Effluent Turbidity of Sedimentation Tank": 0.7,
            "Effluent Turbidity of Sand Filter": 0.11,
        },
        {
            "Date": "2021-01-02",
            "Water Temperature": 12.5,
            "Inflow": 121000,
            "Turbidity": 19.0,
            "pH": 16.5,  # Out-of-bounds pH -> WARNING
            "Ammonia Nitrogen": 0.21,
            "Coagulant Dosage": 46.0,
            "Pre-ozonation": 0.66,
            "Effluent Turbidity of Sedimentation Tank": 0.68,
            "Effluent Turbidity of Sand Filter": 0.10,
        },
        {
            "Date": "2021-01-03",
            "Water Temperature": 13.0,
            "Inflow": 122000,
            "Turbidity": None,  # Missing -> ERROR
            "pH": 7.9,
            "Ammonia Nitrogen": 0.19,
            "Coagulant Dosage": 44.0,
            "Pre-ozonation": 0.64,
            "Effluent Turbidity of Sedimentation Tank": 0.65,
            "Effluent Turbidity of Sand Filter": 0.10,
        },
    ])
    run = ingest_dataframe(
        db_session,
        df,
        dataset_code="DS-001",
        source_filename="ds001_test.xlsx",
        source_path="data/raw/ds001_test.xlsx",
        file_sha256="b" * 64,
        sheet_name="最终数据",
    )
    assert run.total_rows == 4
    assert run.accepted_rows == 1
    assert run.warning_rows == 1
    assert run.error_rows == 2

    # Staging retains all 4 rows; Normalized retains 2 rows (1 ACCEPTED + 1 WARNING); ERROR rows never enter Normalized
    assert db_session.query(StagingMeasurement).count() == 4
    assert db_session.query(NormalizedMeasurement).count() == 2

    # Default analytical/training/compliance query excludes WARNING row
    default_eligible = query_eligible_normalized_measurements(db_session, dataset_code="DS-001")
    assert len(default_eligible) == 1
    assert default_eligible[0].eligibility_status == "ELIGIBLE"

    # Even with include_approved_warnings=True, unapproved WARNING row remains excluded
    still_excluded = query_eligible_normalized_measurements(
        db_session, dataset_code="DS-001", include_approved_warnings=True
    )
    assert len(still_excluded) == 1

    # Explicitly approve the WARNING row and verify opt-in retrieval
    warn_row = db_session.query(NormalizedMeasurement).filter_by(quality_flag="OUT_OF_RANGE_WARNING").one()
    assert warn_row.eligibility_status == "EXCLUDED_WARNING_UNAPPROVED"
    approve_warning_measurement(
        db_session,
        warn_row.id,
        approved_by="qa_engineer",
        approval_note="Verified sensor spike annotation",
    )
    assert len(query_eligible_normalized_measurements(db_session, dataset_code="DS-001")) == 1
    approved_included = query_eligible_normalized_measurements(
        db_session, dataset_code="DS-001", include_approved_warnings=True
    )
    assert len(approved_included) == 2


def test_ingestion_idempotency(db_session):
    df = pd.DataFrame([
        {
            "Sampling date (YYYY-MM-DD)": "2025-03-24",
            "Mixing speed (rpm)": 151,
            "Mixing time (s)": 71,
            "Coagulant concentration (mg/L)": 100.0,
            "Sedimentation time (min)": 10,
            "Trial number (-)": 1,
            "Turbidity (NTU)": 186.5,
        }
    ])
    r1 = ingest_dataframe(
        db_session,
        df,
        dataset_code="DS-004",
        source_filename="DataSet.xlsx",
        source_path="data/raw/ds004/DataSet.xlsx",
        file_sha256="c" * 64,
        sheet_name="Sheet1",
    )
    r2 = ingest_dataframe(
        db_session,
        df,
        dataset_code="DS-004",
        source_filename="DataSet.xlsx",
        source_path="data/raw/ds004/DataSet.xlsx",
        file_sha256="c" * 64,
        sheet_name="Sheet1",
    )
    assert r1.id == r2.id
    assert db_session.query(IngestionRun).count() == 1
    assert db_session.query(NormalizedMeasurement).count() == 1


def test_dataset_type_and_coagulant_family_separation(db_session):
    moringa_df = pd.DataFrame([
        {
            "Sampling date (YYYY-MM-DD)": "2025-03-24",
            "Mixing speed (rpm)": 151,
            "Mixing time (s)": 71,
            "Coagulant concentration (mg/L)": 100.0,
            "Sedimentation time (min)": 10,
            "Trial number (-)": 1,
            "Turbidity (NTU)": 186.5,
        }
    ])
    ingest_dataframe(
        db_session,
        moringa_df,
        dataset_code="DS-004",
        source_filename="DataSet.xlsx",
        source_path="data/raw/ds004/DataSet.xlsx",
        file_sha256="d" * 64,
        sheet_name="Sheet1",
    )
    inorganic_rows = query_eligible_normalized_measurements(db_session, coagulant_family="inorganic_metal_salt")
    natural_rows = query_eligible_normalized_measurements(db_session, coagulant_family="natural_plant_biocoagulant")
    assert len(inorganic_rows) == 0
    assert len(natural_rows) == 1
    assert natural_rows[0].provenance_class == "laboratory_measured"


def test_egyptian_regulatory_benchmarks_compliance_gating(db_session):
    seed_egyptian_regulatory_benchmarks(db_session)

    # Compliance evaluation query must return ONLY verified Decree 182/2025 limits (final_ph)
    enabled = get_compliance_enabled_benchmarks(db_session, standard_code="EGY_DECREE_182_2025")
    assert [b.parameter_code for b in enabled] == ["final_ph"]
    assert (enabled[0].min_limit, enabled[0].max_limit) == (6.5, 8.5)

    # Pending OCR limits must remain disabled for compliance decisions
    pending = (
        db_session.query(RegulatoryBenchmark)
        .filter_by(standard_code="EGY_DECREE_182_2025", validation_status="PENDING_OCR_VERIFICATION")
        .all()
    )
    assert len(pending) == 3
    assert all(b.is_compliance_enabled is False and b.max_limit is None for b in pending)

    # Historical 458/2007 must remain disabled for active compliance decisions
    historical = db_session.query(RegulatoryBenchmark).filter_by(standard_code="EGY_DECREE_458_2007_HISTORICAL").one()
    assert historical.is_active_default is False
    assert historical.is_compliance_enabled is False