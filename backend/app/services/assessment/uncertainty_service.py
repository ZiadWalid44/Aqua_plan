"""Explicit Uncertainty, Missing Evidence & Abstention Policy Service."""

from __future__ import annotations

from typing import Literal

from backend.app.schemas.assessment import (
    RegulatoryParameterResult,
    UncertaintyItem,
    ValidatedMeasurementResult,
)


def evaluate_uncertainty_and_state(
    validated_measurements: list[ValidatedMeasurementResult],
    regulatory_results: list[RegulatoryParameterResult],
    *,
    contact_time_min: float | None = None,
    baffling_factor_t10: float | None = None,
    microbiological_tested: bool = False,
) -> tuple[Literal["ASSESSED", "PARTIALLY_ASSESSED", "INSUFFICIENT_DATA", "OUT_OF_DOMAIN"], list[UncertaintyItem]]:
    uncertainties: list[UncertaintyItem] = []

    usable = [m for m in validated_measurements if m.validation_status in {"VALID", "WARNING"}]
    usable_codes = {m.parameter_code for m in usable}
    out_of_domain = [m for m in usable if m.domain_note is not None]
    inferred_units = [m for m in usable if m.evidence_label == "INFERRED_UNVERIFIED"]

    for req_code, en_msg, ar_msg in [
        ("turbidity", "No valid turbidity measurement provided; particulate loading context cannot be evaluated.", "لا يوجد قياس صالح للعكارة؛ لا يمكن تقييم الحمل العالق."),
        ("ph", "No valid pH measurement provided; Decree 182/2025 pH compliance and HOCl speciation cannot be evaluated.", "لا يوجد قياس صالح للأس الهيدروجيني؛ لا يمكن تقييم مطابقة القرار 182/2025 أو توزيع الكلور."),
        ("chlorine_residual", "No valid free chlorine residual measurement provided; disinfection residual maintenance cannot be evaluated.", "لا يوجد قياس صالح للكلور المتبقي الحر؛ لا يمكن تقييم استمرارية التعقيم."),
    ]:
        if req_code not in usable_codes:
            uncertainties.append(
                UncertaintyItem(
                    code=f"MISSING_{req_code.upper()}",
                    category="missing_measurement",
                    evidence_label="INSUFFICIENT_EVIDENCE",
                    description_en=en_msg,
                    description_ar=ar_msg,
                )
            )

    if "chlorine_residual" not in usable_codes or contact_time_min is None or baffling_factor_t10 is None:
        uncertainties.append(
            UncertaintyItem(
                code="ABSTAIN_DISINFECTION_CT",
                category="missing_hydraulic_disinfection_inputs",
                evidence_label="INSUFFICIENT_EVIDENCE",
                description_en=(
                    "Disinfection CT (C_residual x T10) cannot be calculated or claimed from HOCl speciation alone because "
                    "free chlorine residual, contact_time_min, and/or baffling_factor_t10 are missing."
                ),
                description_ar=(
                    "لا يمكن حساب أو إثبات قيمة التعقيم CT من توزيع HOCl وحده لغياب الكلور المتبقي الحر أو زمن التلامس أو معامل الحواجز T10."
                ),
            )
        )

    if not microbiological_tested:
        uncertainties.append(
            UncertaintyItem(
                code="ABSTAIN_PATHOGEN_REMOVAL",
                category="missing_microbiological_evidence",
                evidence_label="INSUFFICIENT_EVIDENCE",
                description_en=(
                    "No paired raw/treated microbiological data (e.g., E. coli / total coliforms) is present; "
                    "AquaPlan abstains from any pathogen log-removal or microbiological safety claim."
                ),
                description_ar=(
                    "لا تتوفر بيانات ميكروبيولوجية مقترنة (مثل الإشريكية القولونية)؛ يمتنع النظام عن أي ادعاء بإزالة الممرضات أو السلامة الميكروبيولوجية."
                ),
            )
        )

    pending_reg = [r.parameter_code for r in regulatory_results if r.verification_status == "PENDING_OCR_VERIFICATION"]
    if pending_reg:
        uncertainties.append(
            UncertaintyItem(
                code="PENDING_DECREE_182_2025_OCR_LIMITS",
                category="unverified_regulatory_limits",
                evidence_label="INSUFFICIENT_EVIDENCE",
                description_en=(
                    f"Egyptian Decree 182/2025 numerical limits for {pending_reg} remain PENDING_OCR_VERIFICATION "
                    "from the raster-scanned Gazette PDF and are excluded from compliance decisions."
                ),
                description_ar=(
                    f"الحدود الرقمية في القرار المصري 182/2025 للمعاملات {pending_reg} لا تزال في حالة PENDING_OCR_VERIFICATION "
                    "من ملف الجريدة الرسمية المصور وتم استبعادها من قرارات المطابقة."
                ),
            )
        )

    if inferred_units:
        uncertainties.append(
            UncertaintyItem(
                code="INFERRED_UNVERIFIED_UNITS",
                category="unit_provenance_caveat",
                evidence_label="INFERRED_UNVERIFIED",
                description_en=(
                    f"Parameters {[m.parameter_code for m in inferred_units]} carry inferred_unverified unit metadata from the source workbook."
                ),
                description_ar=(
                    f"المعاملات {[m.parameter_code for m in inferred_units]} تحمل وحدات قياس مستنتجة غير مؤكدة من المصدر (inferred_unverified)."
                ),
            )
        )

    if out_of_domain:
        uncertainties.append(
            UncertaintyItem(
                code="OUT_OF_VALIDATED_DATASET_DOMAIN",
                category="domain_extrapolation_warning",
                evidence_label="MEASURED_OPERATIONAL",
                description_en=(
                    f"Parameters {[m.parameter_code for m in out_of_domain]} fall outside at least one reference dataset's observed operating envelope; "
                    "this flags extrapolation limits for dataset-specific models and does not indicate unsafe water."
                ),
                description_ar=(
                    f"المعاملات {[m.parameter_code for m in out_of_domain]} تقع خارج النطاق التشغيلي الملاحظ لإحدى قواعد البيانات المرجعية؛ "
                    "هذا يوضح حدود الاستقراء للنماذج ولا يعني أن المياه غير آمنة."
                ),
            )
        )

    if not usable:
        state: Literal["ASSESSED", "PARTIALLY_ASSESSED", "INSUFFICIENT_DATA", "OUT_OF_DOMAIN"] = "INSUFFICIENT_DATA"
    elif out_of_domain:
        state = "OUT_OF_DOMAIN"
    elif len(usable_codes) < 9 or pending_reg or not microbiological_tested:
        state = "PARTIALLY_ASSESSED"
    else:
        state = "ASSESSED"

    return state, uncertainties