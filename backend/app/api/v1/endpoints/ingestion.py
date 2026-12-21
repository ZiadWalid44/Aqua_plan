"""Versioned /api/v1/ endpoints for Stage 2 Data Integrity, Ingestion & Egyptian Regulatory Benchmarks."""

from __future__ import annotations

import io
import json
from pathlib import Path
from typing import Any

import pandas as pd
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from backend.app.database.base import get_db
from backend.app.database.stage2_models import IngestionRun, RegulatoryBenchmark
from backend.app.services.ingestion_engine import (
    ADAPTER_SPECS,
    DatasetAdapterSpec,
    compute_sha256_bytes,
    get_compliance_enabled_benchmarks,
    ingest_dataframe,
    ingest_local_dataset_file,
    query_eligible_normalized_measurements,
    seed_egyptian_regulatory_benchmarks,
)

router = APIRouter(tags=["stage2-ingestion"])

LOCAL_PORTFOLIO_FILES: list[dict[str, str]] = [
    {"dataset_code": "DS-001", "station_id": "tongji_ds001_plant", "path": "data/raw/mendeley_bjcs3rsfph_v1_data.xlsx"},
    {"dataset_code": "DS-004", "station_id": "ifes_moringa_jar_lab", "path": "data/raw/ds004_moringa_zenodo_21652410/DataSet.xlsx"},
    {"dataset_code": "DS-005", "station_id": "baghdad_kadhimiya", "path": "data/raw/ds005_baghdad_zenodo_22817262/kadhimiya_operational_water_quality_2022_2026.xlsx"},
    {"dataset_code": "DS-005", "station_id": "baghdad_karama", "path": "data/raw/ds005_baghdad_zenodo_22817262/karama_operational_water_quality_2022_2026.xlsx"},
    {"dataset_code": "DS-005", "station_id": "baghdad_resafa", "path": "data/raw/ds005_baghdad_zenodo_22817262/resafa_operational_water_quality_2022_2026.xlsx"},
    {"dataset_code": "DS-005", "station_id": "baghdad_tarmyya", "path": "data/raw/ds005_baghdad_zenodo_22817262/tarmyya_operational_water_quality_2022_2026.xlsx"},
]


@router.get("/ingestion/inventory")
def get_dataset_inventory(db: Session = Depends(get_db)) -> dict[str, Any]:
    items = []
    for entry in LOCAL_PORTFOLIO_FILES:
        p = Path(entry["path"])
        exists = p.exists()
        actual_sha = compute_sha256_bytes(p.read_bytes()) if exists else None
        ingested = (
            db.query(IngestionRun)
            .filter_by(dataset_code=entry["dataset_code"], file_sha256=actual_sha)
            .first()
            if actual_sha
            else None
        )
        spec = ADAPTER_SPECS[entry["dataset_code"]]
        items.append({
            "dataset_code": entry["dataset_code"],
            "station_id": entry["station_id"],
            "path": entry["path"],
            "exists": exists,
            "size_bytes": p.stat().st_size if exists else 0,
            "file_sha256": actual_sha,
            "provenance_class": spec.provenance_class,
            "coagulant_family": spec.coagulant_family,
            "filtration_technology": spec.filtration_technology,
            "ingested": ingested is not None,
            "accepted_rows": ingested.accepted_rows if ingested else 0,
        })
    return {"datasets": items}


@router.post("/ingestion/bootstrap-local")
def bootstrap_local_portfolio(db: Session = Depends(get_db)) -> dict[str, Any]:
    seed_egyptian_regulatory_benchmarks(db)
    runs = []
    for entry in LOCAL_PORTFOLIO_FILES:
        p = Path(entry["path"])
        if not p.exists():
            raise HTTPException(status_code=404, detail=f"Missing local raw dataset: {entry['path']}")
        res = ingest_local_dataset_file(db, entry["dataset_code"], p, station_id=entry["station_id"])
        for r in res:
            runs.append({
                "id": r.id,
                "dataset_code": r.dataset_code,
                "station_id": entry["station_id"],
                "status": r.status,
                "total_rows": r.total_rows,
                "accepted_rows": r.accepted_rows,
                "warning_rows": r.warning_rows,
                "error_rows": r.error_rows,
                "file_sha256": r.file_sha256,
            })
    return {"runs": runs}


@router.get("/ingestion/eligible-summary")
def get_eligible_summary(
    dataset_code: str | None = None,
    include_approved_warnings: bool = False,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    rows = query_eligible_normalized_measurements(
        db,
        dataset_code=dataset_code,
        include_approved_warnings=include_approved_warnings,
    )
    return {
        "dataset_code": dataset_code or "ALL",
        "include_approved_warnings": include_approved_warnings,
        "eligible_count": len(rows),
    }


@router.post("/ingestion/upload")
async def upload_user_dataset(
    file: UploadFile = File(...),
    station_id: str = Form("user_custom_plant"),
    coagulant_family: str = Form("inorganic_metal_salt"),
    filtration_technology: str = Form("conventional_sand_filter"),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    content = await file.read()
    f_sha256 = compute_sha256_bytes(content)
    fname = file.filename or "upload.csv"
    try:
        if fname.lower().endswith(".csv"):
            df = pd.read_csv(io.BytesIO(content))
            sheet = "csv"
        elif fname.lower().endswith((".xlsx", ".xls")):
            xl = pd.ExcelFile(io.BytesIO(content))
            sheet = xl.sheet_names[0]
            df = pd.read_excel(io.BytesIO(content), sheet_name=sheet)
        else:
            raise HTTPException(status_code=400, detail="Unsupported file format. Upload .csv or .xlsx")
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Failed to parse uploaded file: {exc}") from exc

    custom_spec = DatasetAdapterSpec(
        dataset_code="USER_UPLOAD",
        sheet_name=sheet,
        provenance_class="full_scale_measured",
        coagulant_family=coagulant_family,
        filtration_technology=filtration_technology,
        station_id=station_id,
        required_columns=("Date", "Turbidity", "pH"),
        column_map={
            "Date": "measurement_date",
            "Turbidity": "raw_turbidity_ntu",
            "pH": "raw_ph",
            **({"Coagulant Dosage": "coagulant_dose_mg_l"} if "Coagulant Dosage" in df.columns else {}),
            **({"Final Turbidity": "final_turbidity_ntu"} if "Final Turbidity" in df.columns else {}),
        },
        units_metadata={"source": {"unit": "user_supplied", "status": "user_declared"}},
    )
    run = ingest_dataframe(
        db,
        df,
        dataset_code="USER_UPLOAD",
        source_filename=fname,
        source_path=f"uploads/{fname}",
        file_sha256=f_sha256,
        sheet_name=sheet,
        station_id=station_id,
        custom_spec=custom_spec,
    )
    return {
        "id": run.id,
        "dataset_code": run.dataset_code,
        "source_filename": run.source_filename,
        "file_sha256": run.file_sha256,
        "status": run.status,
        "total_rows": run.total_rows,
        "accepted_rows": run.accepted_rows,
        "warning_rows": run.warning_rows,
        "error_rows": run.error_rows,
        "validation_report": json.loads(run.validation_report_json),
    }


@router.get("/ingestion/runs")
def list_ingestion_runs(db: Session = Depends(get_db)) -> dict[str, Any]:
    runs = db.query(IngestionRun).order_by(IngestionRun.id.desc()).all()
    return {
        "runs": [
            {
                "id": r.id,
                "dataset_code": r.dataset_code,
                "source_filename": r.source_filename,
                "sheet_name": r.sheet_name,
                "file_sha256": r.file_sha256,
                "provenance_class": r.provenance_class,
                "coagulant_family": r.coagulant_family,
                "filtration_technology": r.filtration_technology,
                "status": r.status,
                "total_rows": r.total_rows,
                "accepted_rows": r.accepted_rows,
                "warning_rows": r.warning_rows,
                "error_rows": r.error_rows,
                "validation_report": json.loads(r.validation_report_json),
                "created_at": r.created_at.isoformat() if r.created_at else None,
            }
            for r in runs
        ]
    }


@router.get("/regulatory/benchmarks")
def list_regulatory_benchmarks(compliance_only: bool = False, db: Session = Depends(get_db)) -> dict[str, Any]:
    seed_egyptian_regulatory_benchmarks(db)
    rows = get_compliance_enabled_benchmarks(db) if compliance_only else db.query(RegulatoryBenchmark).all()
    return {
        "benchmarks": [
            {
                "id": b.id,
                "standard_code": b.standard_code,
                "is_active_default": b.is_active_default,
                "is_compliance_enabled": b.is_compliance_enabled,
                "effective_date": b.effective_date,
                "parameter_code": b.parameter_code,
                "parameter_name_en": b.parameter_name_en,
                "parameter_name_ar": b.parameter_name_ar,
                "category": b.category,
                "unit": b.unit,
                "min_limit": b.min_limit,
                "max_limit": b.max_limit,
                "sampling_context": b.sampling_context,
                "monitoring_frequency": b.monitoring_frequency,
                "source_citation": b.source_citation,
                "validation_status": b.validation_status,
            }
            for b in rows
        ]
    }