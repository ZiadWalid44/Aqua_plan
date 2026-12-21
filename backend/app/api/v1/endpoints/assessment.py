"""Versioned /api/v1/assessment/* endpoints for Stage 3 Water Quality Assessment Engine."""

from __future__ import annotations

import json
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.app.database.base import get_db
from backend.app.database.stage2_models import RegulatoryBenchmark
from backend.app.database.stage3_models import AssessmentReportRecord
from backend.app.schemas.assessment import (
    AssessmentReportResponse,
    EvaluateRequest,
    SampleSubmissionRequest,
)
from backend.app.services.assessment.engineering_rules import ENGINEERING_RULES_CATALOG
from backend.app.services.assessment.orchestrator import run_assessment, store_sample_submission
from backend.app.services.assessment.parameter_registry import PARAMETER_REGISTRY
from backend.app.services.ingestion_engine import seed_egyptian_regulatory_benchmarks

router = APIRouter(prefix="/assessment", tags=["stage3-assessment"])


@router.post("/samples")
def submit_sample(payload: SampleSubmissionRequest, db: Session = Depends(get_db)) -> dict[str, Any]:
    rec = store_sample_submission(db, payload)
    return {
        "sample_code": rec.sample_code,
        "station_id": rec.station_id,
        "sampling_point": rec.sampling_point,
        "provenance_class": rec.provenance_class,
        "created_at": rec.created_at.isoformat() if rec.created_at else None,
    }


@router.post("/evaluate", response_model=AssessmentReportResponse)
def evaluate_sample(req: EvaluateRequest, db: Session = Depends(get_db)) -> AssessmentReportResponse:
    try:
        return run_assessment(db, req)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/reports/{report_id}", response_model=AssessmentReportResponse)
def get_assessment_report(report_id: str, db: Session = Depends(get_db)) -> AssessmentReportResponse:
    rec = db.query(AssessmentReportRecord).filter_by(report_id=report_id).first()
    if rec is None:
        raise HTTPException(status_code=404, detail=f"Assessment report '{report_id}' not found.")
    return AssessmentReportResponse(**json.loads(rec.report_payload_json))


@router.get("/parameters")
def list_supported_parameters() -> dict[str, Any]:
    return {
        "parameters": [
            {
                "parameter_code": p.parameter_code,
                "display_name_en": p.display_name_en,
                "display_name_ar": p.display_name_ar,
                "canonical_unit": p.canonical_unit,
                "accepted_units": list(p.accepted_units.keys()),
                "physical_bounds": [p.physical_min, p.physical_max],
                "dataset_domains": [
                    {
                        "dataset_code": d.dataset_code,
                        "sampling_points": list(d.sampling_points),
                        "min_val": d.min_val,
                        "max_val": d.max_val,
                        "citation": d.citation,
                    }
                    for d in p.dataset_domains
                ],
                "applicable_sampling_points": list(p.applicable_sampling_points),
                "scientific_limitations_en": p.scientific_limitations_en,
                "scientific_limitations_ar": p.scientific_limitations_ar,
            }
            for p in PARAMETER_REGISTRY.values()
        ]
    }


@router.get("/rules")
def list_engineering_rules() -> dict[str, Any]:
    return {
        "rules": [
            {
                "rule_id": r.rule_id,
                "title_en": r.title_en,
                "title_ar": r.title_ar,
                "trigger_condition_summary": r.trigger_condition_summary,
                "evidence_source": r.evidence_source,
                "limitations": r.limitations,
            }
            for r in ENGINEERING_RULES_CATALOG
        ]
    }


@router.get("/regulatory-profiles")
def list_regulatory_profiles(db: Session = Depends(get_db)) -> dict[str, Any]:
    seed_egyptian_regulatory_benchmarks(db)
    rows = db.query(RegulatoryBenchmark).order_by(RegulatoryBenchmark.id.asc()).all()
    return {
        "default_profile": "EGY_DECREE_182_2025",
        "benchmarks": [
            {
                "standard_code": b.standard_code,
                "is_active_default": b.is_active_default,
                "is_compliance_enabled": b.is_compliance_enabled,
                "effective_date": b.effective_date,
                "parameter_code": b.parameter_code,
                "parameter_name_en": b.parameter_name_en,
                "parameter_name_ar": b.parameter_name_ar,
                "unit": b.unit,
                "min_limit": b.min_limit,
                "max_limit": b.max_limit,
                "sampling_context": b.sampling_context,
                "source_citation": b.source_citation,
                "validation_status": b.validation_status,
            }
            for b in rows
        ],
    }