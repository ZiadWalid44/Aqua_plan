"""Deterministic, idempotent Stage 2 ingestion engine with WARNING isolation & Decree 182/2025 safety."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pandas as pd
from sqlalchemy.orm import Session

from backend.app.database.stage2_models import (
    IngestionRun,
    NormalizedMeasurement,
    RegulatoryBenchmark,
    StagingMeasurement,
)


@dataclass(frozen=True)
class DatasetAdapterSpec:
    dataset_code: str
    sheet_name: str
    provenance_class: str
    coagulant_family: str
    filtration_technology: str
    station_id: str
    required_columns: tuple[str, ...]
    column_map: dict[str, str]
    units_metadata: dict[str, dict[str, str]]


ADAPTER_SPECS: dict[str, DatasetAdapterSpec] = {
    "DS-001": DatasetAdapterSpec(
        dataset_code="DS-001",
        sheet_name="最终数据",
        provenance_class="full_scale_measured",
        coagulant_family="inorganic_metal_salt",
        filtration_technology="conventional_sand_filter",
        station_id="tongji_ds001_plant",
        required_columns=(
            "Date",
            "Water Temperature",
            "Inflow",
            "Turbidity",
            "pH",
            "Ammonia Nitrogen",
            "Coagulant Dosage",
            "Pre-ozonation",
            "Effluent Turbidity of Sedimentation Tank",
            "Effluent Turbidity of Sand Filter",
        ),
        column_map={
            "Date": "measurement_date",
            "Water Temperature": "raw_temperature_c",
            "Inflow": "flow_rate_m3_d",
            "Turbidity": "raw_turbidity_ntu",
            "pH": "raw_ph",
            "Ammonia Nitrogen": "raw_ammonia_n_mg_l",
            "Coagulant Dosage": "coagulant_dose_mg_l",
            "Pre-ozonation": "pre_ozonation_mg_l",
            "Effluent Turbidity of Sedimentation Tank": "clarified_turbidity_ntu",
            "Effluent Turbidity of Sand Filter": "filtered_turbidity_ntu",
        },
        units_metadata={
            "measurement_date": {"unit": "YYYY-MM-DD", "status": "explicit"},
            "raw_temperature_c": {"unit": "C", "status": "inferred_unverified"},
            "flow_rate_m3_d": {"unit": "m3/d", "status": "inferred_unverified"},
            "raw_turbidity_ntu": {"unit": "NTU", "status": "inferred_unverified"},
            "raw_ph": {"unit": "pH_units", "status": "inferred_unverified"},
            "raw_ammonia_n_mg_l": {"unit": "mg/L", "status": "inferred_unverified"},
            "coagulant_dose_mg_l": {"unit": "mg/L", "status": "inferred_unverified_species_unknown"},
            "pre_ozonation_mg_l": {"unit": "mg/L", "status": "inferred_unverified_basis_unknown"},
            "clarified_turbidity_ntu": {"unit": "NTU", "status": "inferred_unverified"},
            "filtered_turbidity_ntu": {"unit": "NTU", "status": "inferred_unverified"},
        },
    ),
    "DS-004": DatasetAdapterSpec(
        dataset_code="DS-004",
        sheet_name="0",
        provenance_class="laboratory_measured",
        coagulant_family="natural_plant_biocoagulant",
        filtration_technology="jar_test_settling",
        station_id="ifes_moringa_jar_lab",
        required_columns=(
            "Sampling date (YYYY-MM-DD)",
            "Mixing speed (rpm)",
            "Mixing time (s)",
            "Coagulant concentration (mg/L)",
            "Sedimentation time (min)",
            "Trial number (-)",
            "Turbidity (NTU)",
        ),
        column_map={
            "Sampling date (YYYY-MM-DD)": "measurement_date",
            "Mixing speed (rpm)": "jar_mixing_speed_rpm",
            "Mixing time (s)": "jar_mixing_time_s",
            "Coagulant concentration (mg/L)": "coagulant_dose_mg_l",
            "Sedimentation time (min)": "jar_settling_time_min",
            "Trial number (-)": "trial_replicate",
            "Turbidity (NTU)": "clarified_turbidity_ntu",
        },
        units_metadata={
            "coagulant_dose_mg_l": {"unit": "mg/L", "status": "explicit_moringa_oleifera"},
            "clarified_turbidity_ntu": {"unit": "NTU", "status": "explicit"},
        },
    ),
    "DS-005": DatasetAdapterSpec(
        dataset_code="DS-005",
        sheet_name="AUTO",
        provenance_class="full_scale_measured",
        coagulant_family="inorganic_metal_salt",
        filtration_technology="conventional_sand_filter",
        station_id="baghdad_station",
        required_columns=(
            "Date",
            "(°C)_raw",
            "(°C)_final",
            "Turb(NTU)_raw",
            "Turb(NTU)_final",
            "Al_raw",
            "Al_final",
            "TDS_raw",
            "TDS_final",
            "pH_raw",
            "pH_final",
            "Chlorine_raw",
            "Chlorine_final",
            "Alkalinity_raw",
            "Alkalinity_final",
            "Cond(us/cm)_raw",
            "Cond(us/cm)_final",
        ),
        column_map={
            "Date": "measurement_date",
            "(°C)_raw": "raw_temperature_c",
            "Turb(NTU)_raw": "raw_turbidity_ntu",
            "Turb(NTU)_final": "final_turbidity_ntu",
            "Al_final": "residual_aluminum_mg_l",
            "TDS_raw": "raw_tds_mg_l",
            "TDS_final": "final_tds_mg_l",
            "pH_raw": "raw_ph",
            "pH_final": "final_ph",
            "Chlorine_final": "free_chlorine_mg_l",
            "Alkalinity_raw": "raw_alkalinity_mg_l",
            "Alkalinity_final": "final_alkalinity_mg_l",
            "Cond(us/cm)_raw": "raw_conductivity_us_cm",
            "Cond(us/cm)_final": "final_conductivity_us_cm",
        },
        units_metadata={
            "raw_turbidity_ntu": {"unit": "NTU", "status": "explicit_data_dictionary"},
            "final_turbidity_ntu": {"unit": "NTU", "status": "explicit_data_dictionary"},
            "residual_aluminum_mg_l": {"unit": "mg/L", "status": "explicit_data_dictionary"},
            "free_chlorine_mg_l": {"unit": "mg/L", "status": "explicit_data_dictionary"},
        },
    ),
}

PHYSICAL_BOUNDS: dict[str, tuple[float, float]] = {
    "raw_temperature_c": (-2.0, 50.0),
    "flow_rate_m3_d": (0.01, 5_000_000.0),
    "raw_turbidity_ntu": (0.0, 10_000.0),
    "clarified_turbidity_ntu": (0.0, 5_000.0),
    "filtered_turbidity_ntu": (0.0, 100.0),
    "final_turbidity_ntu": (0.0, 100.0),
    "raw_ph": (0.0, 14.0),
    "final_ph": (0.0, 14.0),
    "coagulant_dose_mg_l": (0.0, 2_000.0),
    "pre_ozonation_mg_l": (0.0, 50.0),
    "residual_aluminum_mg_l": (0.0, 20.0),
    "free_chlorine_mg_l": (0.0, 25.0),
}


def compute_sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest().lower()


def compute_row_sha256(dataset_code: str, station_id: str, sheet_name: str, row_dict: dict[str, Any]) -> str:
    canonical = json.dumps(
        {"dataset": dataset_code, "station": station_id, "sheet": sheet_name, "row": row_dict},
        sort_keys=True,
        default=str,
        ensure_ascii=False,
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest().lower()


def query_eligible_normalized_measurements(
    db: Session,
    *,
    dataset_code: str | None = None,
    station_id: str | None = None,
    coagulant_family: str | None = None,
    filtration_technology: str | None = None,
    include_approved_warnings: bool = False,
) -> list[NormalizedMeasurement]:
    """
    Canonical downstream query gate for analytical, training, prediction, and compliance consumers.
    - ACCEPTED rows (eligibility_status == 'ELIGIBLE') are included by default.
    - WARNING rows (eligibility_status == 'EXCLUDED_WARNING_UNAPPROVED') are excluded by default.
    - Explicitly approved WARNING rows (eligibility_status == 'APPROVED_WARNING') are included ONLY when include_approved_warnings=True.
    - ERROR rows never exist in NormalizedMeasurement.
    """
    allowed_statuses = ["ELIGIBLE"]
    if include_approved_warnings:
        allowed_statuses.append("APPROVED_WARNING")

    q = db.query(NormalizedMeasurement).filter(NormalizedMeasurement.eligibility_status.in_(allowed_statuses))
    if dataset_code:
        q = q.filter(NormalizedMeasurement.dataset_code == dataset_code)
    if station_id:
        q = q.filter(NormalizedMeasurement.station_id == station_id)
    if coagulant_family:
        q = q.filter(NormalizedMeasurement.coagulant_family == coagulant_family)
    if filtration_technology:
        q = q.filter(NormalizedMeasurement.filtration_technology == filtration_technology)
    return q.all()


def approve_warning_measurement(
    db: Session,
    measurement_id: int,
    *,
    approved_by: str,
    approval_note: str,
) -> NormalizedMeasurement:
    """Explicitly approves a WARNING row for downstream inclusion with full audit trail."""
    row = db.query(NormalizedMeasurement).filter_by(id=measurement_id).first()
    if row is None:
        raise ValueError(f"NormalizedMeasurement {measurement_id} not found.")
    if row.quality_flag != "OUT_OF_RANGE_WARNING":
        raise ValueError(f"Measurement {measurement_id} is not a WARNING row (quality_flag={row.quality_flag}).")
    row.eligibility_status = "APPROVED_WARNING"
    row.is_default_eligible = False  # Still requires explicit opt-in via include_approved_warnings=True
    row.warning_approved_by = approved_by
    row.warning_approval_note = approval_note
    db.commit()
    db.refresh(row)
    return row


def get_compliance_enabled_benchmarks(db: Session, standard_code: str = "EGY_DECREE_182_2025") -> list[RegulatoryBenchmark]:
    """Returns ONLY verified benchmarks enabled for compliance evaluation; PENDING_OCR_VERIFICATION is strictly excluded."""
    return (
        db.query(RegulatoryBenchmark)
        .filter(
            RegulatoryBenchmark.standard_code == standard_code,
            RegulatoryBenchmark.is_compliance_enabled.is_(True),
            RegulatoryBenchmark.validation_status == "VERIFIED_FROM_GAZETTE_TEXT",
        )
        .all()
    )


def seed_egyptian_regulatory_benchmarks(db: Session) -> int:
    """Seeds Decree 182/2025 (only verified limits enabled for compliance) and Decree 458/2007 (historical disabled)."""
    records = [
        {
            "standard_code": "EGY_DECREE_182_2025",
            "is_active_default": True,
            "is_compliance_enabled": True,  # ONLY verified Decree 182/2025 provision enabled for compliance
            "effective_date": "2025-07-18",
            "parameter_code": "final_ph",
            "parameter_name_en": "pH (Treated Potable Water)",
            "parameter_name_ar": "الأس الهيدروجيني لمياه الشرب",
            "category": "chemical",
            "unit": "pH_units",
            "min_limit": 6.5,
            "max_limit": 8.5,
            "sampling_context": "Plant outlet & distribution network",
            "monitoring_frequency": "Routine on all samples (Annex 1, Clause 1)",
            "source_citation": "Egyptian Official Gazette Issue 156 (17 July 2025), Decree 182/2025, Article 1 & Table 1",
            "validation_status": "VERIFIED_FROM_GAZETTE_TEXT",
        },
        {
            "standard_code": "EGY_DECREE_182_2025",
            "is_active_default": True,
            "is_compliance_enabled": False,  # Strictly disabled until scanned Gazette Table 1 is OCR-verified
            "effective_date": "2025-07-18",
            "parameter_code": "final_turbidity_ntu",
            "parameter_name_en": "Turbidity (Treated Outlet)",
            "parameter_name_ar": "العكارة عند مخرج المحطة",
            "category": "physical",
            "unit": "NTU",
            "min_limit": None,
            "max_limit": None,
            "sampling_context": "Filtered / treated plant outlet",
            "monitoring_frequency": "Routine on all samples (Annex 1, Clause 1)",
            "source_citation": "Egyptian Official Gazette Issue 156 (17 July 2025), Decree 182/2025, Table 1",
            "validation_status": "PENDING_OCR_VERIFICATION",
        },
        {
            "standard_code": "EGY_DECREE_182_2025",
            "is_active_default": True,
            "is_compliance_enabled": False,  # Strictly disabled until scanned Gazette Table 1 & Annex 2 are OCR-verified
            "effective_date": "2025-07-18",
            "parameter_code": "free_chlorine_mg_l",
            "parameter_name_en": "Free Residual Chlorine",
            "parameter_name_ar": "الكلور المتبقي الحر",
            "category": "disinfectant",
            "unit": "mg/L",
            "min_limit": None,
            "max_limit": None,
            "sampling_context": "Plant outlet & distribution network",
            "monitoring_frequency": "Routine / self-surveillance (Annex 1 & Annex 2)",
            "source_citation": "Egyptian Official Gazette Issue 156 (17 July 2025), Decree 182/2025, Table 1 & Annex 2",
            "validation_status": "PENDING_OCR_VERIFICATION",
        },
        {
            "standard_code": "EGY_DECREE_182_2025",
            "is_active_default": True,
            "is_compliance_enabled": False,  # Strictly disabled until scanned Gazette Heavy Metals table is OCR-verified
            "effective_date": "2025-07-18",
            "parameter_code": "residual_aluminum_mg_l",
            "parameter_name_en": "Residual Aluminum",
            "parameter_name_ar": "الألومنيوم المتبقي",
            "category": "chemical",
            "unit": "mg/L",
            "min_limit": None,
            "max_limit": None,
            "sampling_context": "Filtered / treated plant outlet",
            "monitoring_frequency": "At least once every 6 months (Annex 1, Clause 2a)",
            "source_citation": "Egyptian Official Gazette Issue 156 (17 July 2025), Decree 182/2025, Heavy Metals Table & Annex 1",
            "validation_status": "PENDING_OCR_VERIFICATION",
        },
        {
            "standard_code": "EGY_DECREE_458_2007_HISTORICAL",
            "is_active_default": False,
            "is_compliance_enabled": False,  # Historical superseded standard; never used as active default
            "effective_date": "2007-11-01",
            "parameter_code": "final_turbidity_ntu",
            "parameter_name_en": "Turbidity (Historical 458/2007)",
            "parameter_name_ar": "العكارة (قرار 458 لسنة 2007 الملغى)",
            "category": "physical",
            "unit": "NTU",
            "min_limit": 0.0,
            "max_limit": 1.0,
            "sampling_context": "Treated plant outlet (historical)",
            "monitoring_frequency": "Superseded on 2025-07-18 by Decree 182/2025",
            "source_citation": "MoHP Decree 458/2007 (Superseded)",
            "validation_status": "HISTORICAL_SUPERSEDED",
        },
    ]

    inserted = 0
    for rec in records:
        exists = (
            db.query(RegulatoryBenchmark)
            .filter_by(
                standard_code=rec["standard_code"],
                parameter_code=rec["parameter_code"],
                sampling_context=rec["sampling_context"],
            )
            .first()
        )
        if not exists:
            db.add(RegulatoryBenchmark(**rec))
            inserted += 1
        else:
            exists.is_compliance_enabled = rec["is_compliance_enabled"]
            exists.validation_status = rec["validation_status"]
    db.commit()
    return inserted


def ingest_dataframe(
    db: Session,
    df: pd.DataFrame,
    *,
    dataset_code: str,
    source_filename: str,
    source_path: str,
    file_sha256: str,
    sheet_name: str,
    station_id: str | None = None,
    custom_spec: DatasetAdapterSpec | None = None,
) -> IngestionRun:
    """Validates and stages every row before promoting ACCEPTED (eligible) and WARNING (quarantined) rows."""
    spec = custom_spec or ADAPTER_SPECS[dataset_code]
    resolved_station = station_id or spec.station_id

    existing = (
        db.query(IngestionRun)
        .filter_by(dataset_code=dataset_code, file_sha256=file_sha256, sheet_name=sheet_name)
        .first()
    )
    if existing is not None:
        return existing

    missing_cols = [c for c in spec.required_columns if c not in df.columns]
    if missing_cols:
        failed_run = IngestionRun(
            dataset_code=dataset_code,
            source_filename=source_filename,
            source_path=source_path,
            file_sha256=file_sha256,
            sheet_name=sheet_name,
            provenance_class=spec.provenance_class,
            coagulant_family=spec.coagulant_family,
            filtration_technology=spec.filtration_technology,
            status="FAILED",
            total_rows=int(len(df)),
            accepted_rows=0,
            warning_rows=0,
            error_rows=int(len(df)),
            validation_report_json=json.dumps({"schema_errors": [f"Missing required columns: {missing_cols}"]}),
        )
        db.add(failed_run)
        db.commit()
        db.refresh(failed_run)
        return failed_run

    run = IngestionRun(
        dataset_code=dataset_code,
        source_filename=source_filename,
        source_path=source_path,
        file_sha256=file_sha256,
        sheet_name=sheet_name,
        provenance_class=spec.provenance_class,
        coagulant_family=spec.coagulant_family,
        filtration_technology=spec.filtration_technology,
        status="COMPLETED",
        total_rows=int(len(df)),
    )
    db.add(run)
    db.flush()

    accepted = 0
    warnings = 0
    errors = 0
    seen_row_hashes: set[str] = set()
    sample_issues: list[dict[str, Any]] = []

    for idx, row in df.iterrows():
        row_num = int(idx) + 2
        raw_dict = {str(k): (None if pd.isna(v) else (v.item() if hasattr(v, "item") else v)) for k, v in row.items()}
        r_hash = compute_row_sha256(dataset_code, resolved_station, sheet_name, raw_dict)

        msgs: list[str] = []
        status = "ACCEPTED"

        if r_hash in seen_row_hashes:
            status = "ERROR"
            msgs.append("Duplicate row payload detected within file.")
        seen_row_hashes.add(r_hash)

        mapped_values: dict[str, Any] = {}
        for src_col, target_col in spec.column_map.items():
            val = raw_dict.get(src_col)
            if val is None or (isinstance(val, str) and not val.strip()):
                status = "ERROR"
                msgs.append(f"Missing required value in '{src_col}'.")
                continue

            if target_col == "measurement_date":
                mapped_values[target_col] = str(val)[:10]
            elif target_col == "trial_replicate":
                try:
                    mapped_values[target_col] = int(float(val))
                except (ValueError, TypeError):
                    status = "ERROR"
                    msgs.append(f"Non-integer replicate in '{src_col}': {val!r}")
            else:
                try:
                    fval = float(val)
                    mapped_values[target_col] = fval
                    if target_col in PHYSICAL_BOUNDS:
                        lo, hi = PHYSICAL_BOUNDS[target_col]
                        if not (lo <= fval <= hi):
                            if status != "ERROR":
                                status = "WARNING"
                            msgs.append(f"Value {fval} for '{target_col}' outside physical bounds [{lo}, {hi}].")
                except (ValueError, TypeError):
                    status = "ERROR"
                    msgs.append(f"Invalid numeric value in '{src_col}': {val!r}")

        if status != "ACCEPTED" and len(sample_issues) < 50:
            sample_issues.append({"row_number": row_num, "status": status, "messages": msgs})

        staging = StagingMeasurement(
            ingestion_run_id=run.id,
            dataset_code=dataset_code,
            sheet_name=sheet_name,
            source_row_number=row_num,
            row_sha256=r_hash,
            validation_status=status,
            validation_messages_json=json.dumps(msgs, ensure_ascii=False),
            raw_payload_json=json.dumps(raw_dict, default=str, ensure_ascii=False),
        )
        db.add(staging)
        db.flush()

        # ERROR rows are retained in staging for audit and NEVER promoted to NormalizedMeasurement
        if status == "ERROR":
            errors += 1
            continue

        is_warning = status == "WARNING"
        if is_warning:
            warnings += 1
        else:
            accepted += 1

        norm = NormalizedMeasurement(
            ingestion_run_id=run.id,
            staging_id=staging.id,
            dataset_code=dataset_code,
            station_id=resolved_station,
            provenance_class=spec.provenance_class,
            coagulant_family=spec.coagulant_family,
            filtration_technology=spec.filtration_technology,
            source_row_number=row_num,
            row_sha256=r_hash,
            units_metadata_json=json.dumps(spec.units_metadata),
            quality_flag="OUT_OF_RANGE_WARNING" if is_warning else "CLEAN",
            eligibility_status="EXCLUDED_WARNING_UNAPPROVED" if is_warning else "ELIGIBLE",
            is_default_eligible=not is_warning,
            **mapped_values,
        )
        db.add(norm)

    run.accepted_rows = accepted
    run.warning_rows = warnings
    run.error_rows = errors
    run.validation_report_json = json.dumps(
        {
            "dataset_code": dataset_code,
            "station_id": resolved_station,
            "sheet_name": sheet_name,
            "total_rows": run.total_rows,
            "accepted_rows": accepted,
            "warning_rows": warnings,
            "error_rows": errors,
            "sample_issues": sample_issues,
        },
        ensure_ascii=False,
    )
    db.commit()
    db.refresh(run)
    return run


def ingest_local_dataset_file(db: Session, dataset_code: str, file_path: Path, station_id: str | None = None) -> list[IngestionRun]:
    """Reads an immutable local raw file and ingests its target worksheet(s) without modifying the file."""
    if not file_path.exists():
        raise FileNotFoundError(f"Raw dataset file not found: {file_path}")
    raw_bytes = file_path.read_bytes()
    f_sha256 = compute_sha256_bytes(raw_bytes)
    spec = ADAPTER_SPECS[dataset_code]

    xl = pd.ExcelFile(file_path)
    if spec.sheet_name == "AUTO":
        target_sheet = "Unified" if "Unified" in xl.sheet_names else xl.sheet_names[0]
    elif spec.sheet_name == "0":
        target_sheet = xl.sheet_names[0]
    else:
        if spec.sheet_name not in xl.sheet_names:
            raise ValueError(f"Expected sheet '{spec.sheet_name}' not found in {file_path.name}; available: {xl.sheet_names}")
        target_sheet = spec.sheet_name

    df = pd.read_excel(file_path, sheet_name=target_sheet)
    run = ingest_dataframe(
        db,
        df,
        dataset_code=dataset_code,
        source_filename=file_path.name,
        source_path=str(file_path).replace("\\", "/"),
        file_sha256=f_sha256,
        sheet_name=target_sheet,
        station_id=station_id,
    )
    return [run]