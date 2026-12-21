"""Stage 3 Water Quality Assessment Orchestrator (persistence + Stage 2 bridge)."""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy.orm import Session

from backend.app.database.stage2_models import NormalizedMeasurement
from backend.app.database.stage3_models import AssessmentReportRecord, AssessmentSampleRecord
from backend.app.schemas.assessment import (
    AssessmentReportResponse,
    EvaluateRequest,
    MeasurementInput,
    SampleSubmissionRequest,
)
from backend.app.services.assessment.engineering_rules import evaluate_engineering_rules
from backend.app.services.assessment.parameter_registry import PARAMETER_REGISTRY, STAGE2_TO_ASSESSMENT_MAP
from backend.app.services.assessment.regulatory_service import evaluate_regulatory_compliance
from backend.app.services.assessment.uncertainty_service import evaluate_uncertainty_and_state
from backend.app.services.assessment.validation_service import validate_sample_measurements

DISCLAIMER_EN = (
    "Decision-Support Assessment Only: AquaPlan provides deterministic engineering and partial regulatory context. "
    "It is not a certified drinking-water safety determination, autonomous controller, chemical dosing optimizer, or substitute for accredited laboratory testing."
)
DISCLAIMER_AR = (
    "تقييم لدعم القرار الهندسي فقط: يقدم AquaPlan تحليلاً هندسياً وتنظيمياً جزئياً ولا يُعد شهادة سلامة لمياه الشرب أو بديلاً عن التحاليل المعملية المعتمدة."
)
REG_SCOPE_EN = "Compliance could only be assessed for the verified parameters listed below. This is not a complete drinking-water safety determination."
REG_SCOPE_AR = "تم تقييم المطابقة فقط للمعاملات الموثقة المدرجة أدناه. لا يمثل هذا التقييم حكماً شاملاً على سلامة مياه الشرب."


def store_sample_submission(db: Session, payload: SampleSubmissionRequest) -> AssessmentSampleRecord:
    sample_code = f"SMP-{uuid.uuid4().hex[:12].upper()}"
    rec = AssessmentSampleRecord(
        sample_code=sample_code,
        source_type="user_entered",
        source_reference=payload.source_reference,
        station_id=payload.station_id,
        sampling_point=payload.sampling_point,
        sampling_timestamp=payload.sampling_timestamp,
        provenance_class=payload.provenance_class,
        coagulant_family=payload.coagulant_family,
        filtration_technology=payload.filtration_technology,
        raw_measurements_json=json.dumps(
            {
                "contact_time_min": payload.contact_time_min,
                "baffling_factor_t10": payload.baffling_factor_t10,
                "microbiological_tested": payload.microbiological_tested,
                "measurements": [m.model_dump() for m in payload.measurements],
            },
            ensure_ascii=False,
        ),
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return rec


def load_stage2_measurement_as_sample(
    db: Session,
    measurement_id: int,
    *,
    include_approved_warning: bool = False,
    warning_approval_actor: str | None = None,
) -> tuple[SampleSubmissionRequest, str]:
    row = db.query(NormalizedMeasurement).filter_by(id=measurement_id).first()
    if row is None:
        raise ValueError(f"Stage 2 NormalizedMeasurement id={measurement_id} not found.")

    if row.eligibility_status == "EXCLUDED_WARNING_UNAPPROVED":
        raise PermissionError(
            f"NormalizedMeasurement id={measurement_id} has unapproved WARNING status (EXCLUDED_WARNING_UNAPPROVED) and cannot be evaluated."
        )
    if row.eligibility_status == "APPROVED_WARNING":
        if not include_approved_warning or not warning_approval_actor:
            raise PermissionError(
                f"NormalizedMeasurement id={measurement_id} is an APPROVED_WARNING row; caller must explicitly pass include_approved_warning=True and warning_approval_actor."
            )

    units_meta = json.loads(row.units_metadata_json or "{}")
    measurements: list[MeasurementInput] = []
    for col_name, (canon_code, sp, meta_key) in STAGE2_TO_ASSESSMENT_MAP.items():
        val = getattr(row, col_name, None)
        if val is not None:
            spec = PARAMETER_REGISTRY[canon_code]
            meta_entry = units_meta.get(meta_key, {})
            unit_status = meta_entry.get("status", "explicit")
            measurements.append(
                MeasurementInput(
                    parameter_code=canon_code,
                    value=val,
                    unit=spec.canonical_unit,
                    sampling_point=sp,  # type: ignore[arg-type]
                    sampling_timestamp=row.measurement_date,
                    source_reference=f"{row.dataset_code}:row_{row.source_row_number}",
                    provenance_class=row.provenance_class,
                    unit_verification_status=unit_status,
                )
            )

    sample_req = SampleSubmissionRequest(
        station_id=row.station_id,
        sampling_point="treated_outlet" if row.final_ph is not None or row.final_turbidity_ntu is not None else "raw_intake",
        sampling_timestamp=row.measurement_date,
        source_reference=f"stage2_normalized:{row.dataset_code}:id={row.id}",
        provenance_class=row.provenance_class,
        coagulant_family=row.coagulant_family,
        filtration_technology=row.filtration_technology,
        measurements=measurements,
    )
    return sample_req, f"S2-NORM-{row.id}"


def run_assessment(db: Session, req: EvaluateRequest) -> AssessmentReportResponse:
    contact_time_min: float | None = None
    baffling_factor_t10: float | None = None
    microbiological_tested = False

    if req.stage2_measurement_id is not None:
        sample_req, sample_code = load_stage2_measurement_as_sample(
            db,
            req.stage2_measurement_id,
            include_approved_warning=req.include_approved_warning,
            warning_approval_actor=req.warning_approval_actor,
        )
    elif req.sample_code is not None:
        rec = db.query(AssessmentSampleRecord).filter_by(sample_code=req.sample_code).first()
        if rec is None:
            raise ValueError(f"Sample '{req.sample_code}' not found.")
        raw_blob = json.loads(rec.raw_measurements_json)
        contact_time_min = raw_blob.get("contact_time_min")
        baffling_factor_t10 = raw_blob.get("baffling_factor_t10")
        microbiological_tested = bool(raw_blob.get("microbiological_tested", False))
        sample_req = SampleSubmissionRequest(
            station_id=rec.station_id,
            sampling_point=rec.sampling_point,  # type: ignore[arg-type]
            sampling_timestamp=rec.sampling_timestamp,
            source_reference=rec.source_reference,
            provenance_class=rec.provenance_class,
            coagulant_family=rec.coagulant_family,
            filtration_technology=rec.filtration_technology,
            contact_time_min=contact_time_min,
            baffling_factor_t10=baffling_factor_t10,
            microbiological_tested=microbiological_tested,
            measurements=[MeasurementInput(**m) for m in raw_blob.get("measurements", [])],
        )
        sample_code = rec.sample_code
    elif req.sample is not None:
        stored = store_sample_submission(db, req.sample)
        sample_req = req.sample
        sample_code = stored.sample_code
        contact_time_min = req.sample.contact_time_min
        baffling_factor_t10 = req.sample.baffling_factor_t10
        microbiological_tested = req.sample.microbiological_tested
    else:
        raise ValueError("Provide one of: 'sample', 'sample_code', or 'stage2_measurement_id'.")

    validated, char_summary = validate_sample_measurements(
        sample_req.measurements,
        default_sampling_point=sample_req.sampling_point,
        default_timestamp=sample_req.sampling_timestamp,
    )
    reg_results = evaluate_regulatory_compliance(db, validated, profile_code=req.regulatory_profile)
    eng_results = evaluate_engineering_rules(validated)
    state, uncertainties = evaluate_uncertainty_and_state(
        validated,
        reg_results,
        contact_time_min=contact_time_min,
        baffling_factor_t10=baffling_factor_t10,
        microbiological_tested=microbiological_tested,
    )

    report_id = f"RPT-{uuid.uuid4().hex[:12].upper()}"
    created_at = datetime.now(timezone.utc).isoformat()
    report = AssessmentReportResponse(
        report_id=report_id,
        sample_code=sample_code,
        engine_version="stage3-v1.0.0",
        created_at=created_at,
        assessment_state=state,
        decision_support_disclaimer_en=DISCLAIMER_EN,
        decision_support_disclaimer_ar=DISCLAIMER_AR,
        regulatory_scope_statement_en=REG_SCOPE_EN,
        regulatory_scope_statement_ar=REG_SCOPE_AR,
        sample_metadata={
            "station_id": sample_req.station_id,
            "default_sampling_point": sample_req.sampling_point,
            "sampling_timestamp": sample_req.sampling_timestamp,
            "source_reference": sample_req.source_reference,
            "provenance_class": sample_req.provenance_class,
            "coagulant_family": sample_req.coagulant_family,
            "filtration_technology": sample_req.filtration_technology,
        },
        measurement_validation=validated,
        characterization_summary=char_summary,
        regulatory_assessment=reg_results,
        engineering_interpretations=eng_results,
        missing_evidence_and_uncertainty=uncertainties,
    )

    db_report = AssessmentReportRecord(
        report_id=report_id,
        sample_code=sample_code,
        engine_version="stage3-v1.0.0",
        regulatory_profile=req.regulatory_profile,
        assessment_state=state,
        report_payload_json=report.model_dump_json(),
    )
    db.add(db_report)
    db.commit()
    return report