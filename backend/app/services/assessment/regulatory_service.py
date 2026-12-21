"""Egyptian Decree 182/2025 Regulatory Assessment Service with strict compliance-gating."""

from __future__ import annotations

from sqlalchemy.orm import Session

from backend.app.database.stage2_models import RegulatoryBenchmark
from backend.app.schemas.assessment import RegulatoryParameterResult, ValidatedMeasurementResult
from backend.app.services.ingestion_engine import seed_egyptian_regulatory_benchmarks

REGULATORY_TO_CANONICAL_PARAM: dict[str, str] = {
    "final_ph": "ph",
    "final_turbidity_ntu": "turbidity",
    "free_chlorine_mg_l": "chlorine_residual",
    "residual_aluminum_mg_l": "aluminum",
}

COMPATIBLE_REGULATORY_SAMPLING_POINTS = {"treated_outlet", "distribution_network"}


def evaluate_regulatory_compliance(
    db: Session,
    validated_measurements: list[ValidatedMeasurementResult],
    *,
    profile_code: str = "EGY_DECREE_182_2025",
) -> list[RegulatoryParameterResult]:
    """
    Evaluates compliance ONLY against verified benchmarks with is_compliance_enabled=True.
    - Historical Decree 458/2007 is never allowed as active compliance target.
    - PENDING_OCR_VERIFICATION benchmarks always return NOT_ASSESSED.
    - Incompatible sampling points (e.g., raw_intake) or missing data never produce COMPLIANT.
    """
    seed_egyptian_regulatory_benchmarks(db)

    if profile_code == "EGY_DECREE_458_2007_HISTORICAL":
        raise ValueError("EGY_DECREE_458_2007_HISTORICAL is revoked and cannot be used for active compliance evaluation.")

    benchmarks = (
        db.query(RegulatoryBenchmark)
        .filter(RegulatoryBenchmark.standard_code == profile_code)
        .order_by(RegulatoryBenchmark.id.asc())
        .all()
    )
    if not benchmarks:
        raise ValueError(f"Unknown regulatory profile: {profile_code}")

    # Index valid/warning measurements by canonical parameter_code
    usable_by_param: dict[str, list[ValidatedMeasurementResult]] = {}
    for m in validated_measurements:
        if m.validation_status in {"VALID", "WARNING"} and m.normalized_value is not None:
            usable_by_param.setdefault(m.parameter_code, []).append(m)

    results: list[RegulatoryParameterResult] = []
    for b in benchmarks:
        canon_code = REGULATORY_TO_CANONICAL_PARAM.get(b.parameter_code, b.parameter_code)
        candidates = usable_by_param.get(canon_code, [])
        matching_sp = [c for c in candidates if c.sampling_point in COMPATIBLE_REGULATORY_SAMPLING_POINTS]

        # Rule 1 & 3: Unverified or compliance-disabled benchmark -> NOT_ASSESSED
        if not b.is_compliance_enabled or b.validation_status != "VERIFIED_FROM_GAZETTE_TEXT":
            results.append(
                RegulatoryParameterResult(
                    parameter_code=b.parameter_code,
                    parameter_name_en=b.parameter_name_en,
                    parameter_name_ar=b.parameter_name_ar,
                    benchmark_profile=b.standard_code,
                    benchmark_version=b.effective_date,
                    source_reference=b.source_citation,
                    verification_status=b.validation_status,
                    is_compliance_enabled=False,
                    status="NOT_ASSESSED",
                    measurement_used=matching_sp[0].normalized_value if matching_sp else None,
                    unit=b.unit,
                    min_limit=b.min_limit,
                    max_limit=b.max_limit,
                    sampling_point=matching_sp[0].sampling_point if matching_sp else "not_applicable",
                    explanation_en=(
                        f"Benchmark '{b.parameter_name_en}' under {b.standard_code} is {b.validation_status} "
                        f"(is_compliance_enabled=False); numeric limit is not verified for compliance evaluation."
                    ),
                    explanation_ar=(
                        f"معيار '{b.parameter_name_ar}' في {b.standard_code} حالته {b.validation_status} "
                        f"(غير مفعّل للمطابقة)؛ الحد الرقمي غير موثق بعد ولا يُستخدم في قرارات المطابقة."
                    ),
                    reason_if_not_assessed=f"Benchmark status is {b.validation_status}; awaiting OCR table verification.",
                )
            )
            continue

        # Rule 6 & 7: Missing measurement or incompatible sampling point -> INSUFFICIENT_EVIDENCE
        if not matching_sp:
            reason = (
                f"Measurement available only at incompatible sampling point '{candidates[0].sampling_point}' (expected treated_outlet or distribution_network)."
                if candidates
                else f"No valid measurement provided for '{canon_code}' at treated_outlet or distribution_network."
            )
            results.append(
                RegulatoryParameterResult(
                    parameter_code=b.parameter_code,
                    parameter_name_en=b.parameter_name_en,
                    parameter_name_ar=b.parameter_name_ar,
                    benchmark_profile=b.standard_code,
                    benchmark_version=b.effective_date,
                    source_reference=b.source_citation,
                    verification_status=b.validation_status,
                    is_compliance_enabled=True,
                    status="INSUFFICIENT_EVIDENCE",
                    measurement_used=None,
                    unit=b.unit,
                    min_limit=b.min_limit,
                    max_limit=b.max_limit,
                    sampling_point=candidates[0].sampling_point if candidates else "missing",
                    explanation_en=f"Cannot assess {b.parameter_name_en}: {reason}",
                    explanation_ar=f"تعذر تقييم مطابقة {b.parameter_name_ar}: {reason}",
                    reason_if_not_assessed=reason,
                )
            )
            continue

        meas = matching_sp[0]
        if meas.normalized_unit != b.unit:
            results.append(
                RegulatoryParameterResult(
                    parameter_code=b.parameter_code,
                    parameter_name_en=b.parameter_name_en,
                    parameter_name_ar=b.parameter_name_ar,
                    benchmark_profile=b.standard_code,
                    benchmark_version=b.effective_date,
                    source_reference=b.source_citation,
                    verification_status=b.validation_status,
                    is_compliance_enabled=True,
                    status="INSUFFICIENT_EVIDENCE",
                    measurement_used=meas.normalized_value,
                    unit=b.unit,
                    min_limit=b.min_limit,
                    max_limit=b.max_limit,
                    sampling_point=meas.sampling_point,
                    explanation_en=f"Unit mismatch ({meas.normalized_unit} vs {b.unit}); comparison blocked.",
                    explanation_ar=f"عدم تطابق وحدات القياس ({meas.normalized_unit} مقابل {b.unit})؛ تم إيقاف المقارنة.",
                    reason_if_not_assessed="Unit mismatch between measurement and regulatory benchmark.",
                )
            )
            continue

        val = float(meas.normalized_value)
        within_min = b.min_limit is None or val >= b.min_limit
        within_max = b.max_limit is None or val <= b.max_limit
        is_ok = within_min and within_max

        results.append(
            RegulatoryParameterResult(
                parameter_code=b.parameter_code,
                parameter_name_en=b.parameter_name_en,
                parameter_name_ar=b.parameter_name_ar,
                benchmark_profile=b.standard_code,
                benchmark_version=b.effective_date,
                source_reference=b.source_citation,
                verification_status=b.validation_status,
                is_compliance_enabled=True,
                status="COMPLIANT" if is_ok else "NON_COMPLIANT",
                measurement_used=val,
                unit=b.unit,
                min_limit=b.min_limit,
                max_limit=b.max_limit,
                sampling_point=meas.sampling_point,
                explanation_en=(
                    f"{b.parameter_name_en} = {val} {b.unit} at {meas.sampling_point} is "
                    f"{'within' if is_ok else 'outside'} verified {b.standard_code} range [{b.min_limit}, {b.max_limit}]."
                ),
                explanation_ar=(
                    f"قيمة {b.parameter_name_ar} = {val} {b.unit} عند {meas.sampling_point} "
                    f"{'مطابقة' if is_ok else 'غير مطابقة'} للنطاق الموثق في {b.standard_code} [{b.min_limit}, {b.max_limit}]."
                ),
            )
        )

    return results