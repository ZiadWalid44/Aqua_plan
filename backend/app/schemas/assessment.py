"""Pydantic v2 request and response contracts for Stage 3 Water Quality Assessment Engine."""

from __future__ import annotations

from typing import Any, Literal
from pydantic import BaseModel, Field, ConfigDict


SamplingPointType = Literal[
    "raw_intake",
    "clarified_outlet",
    "filtered_outlet",
    "treated_outlet",
    "distribution_network",
    "jar_test_beaker",
    "unknown",
]


class MeasurementInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    parameter_code: str = Field(..., min_length=1, max_length=64)
    value: Any = Field(..., description="Numeric measurement value; NaN/Inf are caught safely during validation.")
    unit: str | None = Field(default=None, max_length=32)
    sampling_point: SamplingPointType | None = Field(default=None)
    sampling_timestamp: str | None = Field(default=None, max_length=64)
    measurement_method: str | None = Field(default=None, max_length=128)
    reference_temperature_c: float | None = Field(default=None)
    source_reference: str | None = Field(default=None, max_length=255)
    provenance_class: str = Field(default="measured_operational", max_length=64)
    unit_verification_status: str = Field(default="explicit", max_length=64)


class SampleSubmissionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    station_id: str = Field(default="user_station", min_length=1, max_length=128)
    sampling_point: SamplingPointType = Field(default="raw_intake")
    sampling_timestamp: str | None = Field(default=None, max_length=64)
    source_reference: str = Field(default="manual_entry", max_length=255)
    provenance_class: str = Field(default="measured_operational", max_length=64)
    coagulant_family: str = Field(default="not_applicable", max_length=64)
    filtration_technology: str = Field(default="not_applicable", max_length=64)
    contact_time_min: float | None = Field(default=None)
    baffling_factor_t10: float | None = Field(default=None)
    microbiological_tested: bool = Field(default=False)
    measurements: list[MeasurementInput] = Field(default_factory=list)


class EvaluateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sample_code: str | None = Field(default=None, description="Existing stored sample_code")
    stage2_measurement_id: int | None = Field(default=None, description="Optional Stage 2 NormalizedMeasurement ID")
    include_approved_warning: bool = Field(default=False)
    warning_approval_actor: str | None = Field(default=None)
    sample: SampleSubmissionRequest | None = Field(default=None)
    regulatory_profile: str = Field(default="EGY_DECREE_182_2025")


class ValidatedMeasurementResult(BaseModel):
    parameter_code: str
    display_name_en: str
    display_name_ar: str
    original_value: Any
    original_unit: str | None
    normalized_value: float | None
    normalized_unit: str | None
    conversion_rule: str
    sampling_point: str
    sampling_timestamp: str | None
    measurement_method: str | None = None
    reference_temperature_c: float | None = None
    validation_status: Literal["VALID", "WARNING", "INVALID", "MISSING"]
    evidence_label: str
    messages: list[str]
    in_dataset_domain: bool | None = None
    domain_note: str | None = None


class RegulatoryParameterResult(BaseModel):
    parameter_code: str
    parameter_name_en: str
    parameter_name_ar: str
    benchmark_profile: str
    benchmark_version: str
    source_reference: str
    verification_status: str
    is_compliance_enabled: bool
    status: Literal["COMPLIANT", "NON_COMPLIANT", "NOT_ASSESSED", "INSUFFICIENT_EVIDENCE"]
    measurement_used: float | None
    unit: str
    min_limit: float | None
    max_limit: float | None
    sampling_point: str
    explanation_en: str
    explanation_ar: str
    reason_if_not_assessed: str | None = None


class EngineeringInterpretationItem(BaseModel):
    rule_id: str
    title_en: str
    title_ar: str
    triggering_measurements: dict[str, Any]
    evidence_source: str
    evidence_classification: str
    explanation_en: str
    explanation_ar: str
    limitations_en: str
    limitations_ar: str
    suggested_additional_measurements: list[str]


class UncertaintyItem(BaseModel):
    code: str
    category: str
    evidence_label: str
    description_en: str
    description_ar: str


class AssessmentReportResponse(BaseModel):
    report_id: str
    sample_code: str
    engine_version: str
    created_at: str
    assessment_state: Literal["ASSESSED", "PARTIALLY_ASSESSED", "INSUFFICIENT_DATA", "OUT_OF_DOMAIN"]
    decision_support_disclaimer_en: str
    decision_support_disclaimer_ar: str
    regulatory_scope_statement_en: str
    regulatory_scope_statement_ar: str
    sample_metadata: dict[str, Any]
    measurement_validation: list[ValidatedMeasurementResult]
    characterization_summary: dict[str, Any]
    regulatory_assessment: list[RegulatoryParameterResult]
    engineering_interpretations: list[EngineeringInterpretationItem]
    missing_evidence_and_uncertainty: list[UncertaintyItem]