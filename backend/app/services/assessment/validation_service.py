"""Stage 3 Measurement Validation & Safe Unit Normalization Service with Method-Comparability & Domain Audit."""

from __future__ import annotations

import math
from datetime import datetime
from typing import Any

from backend.app.schemas.assessment import MeasurementInput, ValidatedMeasurementResult
from backend.app.services.assessment.parameter_registry import PARAMETER_REGISTRY


def _is_valid_iso_timestamp(ts: str | None) -> bool:
    if ts is None or not ts.strip():
        return True
    try:
        datetime.fromisoformat(ts.replace("Z", "+00:00"))
        return True
    except ValueError:
        return False


def validate_sample_measurements(
    measurements: list[MeasurementInput],
    *,
    default_sampling_point: str,
    default_timestamp: str | None = None,
) -> tuple[list[ValidatedMeasurementResult], dict[str, Any]]:
    results: list[ValidatedMeasurementResult] = []
    seen_keys: set[tuple[str, str]] = set()
    received_params: set[str] = set()
    valid_by_param: dict[str, list[ValidatedMeasurementResult]] = {}
    excluded_items: list[dict[str, Any]] = []
    out_of_domain_details: list[dict[str, Any]] = []

    for item in measurements:
        code = item.parameter_code.strip().lower()
        sp = (item.sampling_point or default_sampling_point or "unknown").strip()
        ts = item.sampling_timestamp or default_timestamp
        method_str = item.measurement_method.strip() if item.measurement_method else None
        received_params.add(code)

        if code in {"chlorine_dose", "applied_chlorine_dose", "combined_chlorine", "total_chlorine"}:
            res = ValidatedMeasurementResult(
                parameter_code=code,
                display_name_en=code,
                display_name_ar=code,
                original_value=item.value,
                original_unit=item.unit,
                normalized_value=None,
                normalized_unit=None,
                conversion_rule="prohibited_chemical_conflation",
                sampling_point=sp,
                sampling_timestamp=ts,
                measurement_method=method_str,
                reference_temperature_c=item.reference_temperature_c,
                validation_status="INVALID",
                evidence_label="INSUFFICIENT_EVIDENCE",
                messages=[
                    f"'{code}' is chemically distinct from free residual chlorine ('chlorine_residual') and cannot be substituted for it."
                ],
            )
            results.append(res)
            excluded_items.append({"parameter_code": code, "reason": res.messages[0]})
            continue

        spec = PARAMETER_REGISTRY.get(code)
        if spec is None:
            res = ValidatedMeasurementResult(
                parameter_code=code,
                display_name_en=code,
                display_name_ar=code,
                original_value=item.value,
                original_unit=item.unit,
                normalized_value=None,
                normalized_unit=None,
                conversion_rule="unsupported_parameter",
                sampling_point=sp,
                sampling_timestamp=ts,
                measurement_method=method_str,
                reference_temperature_c=item.reference_temperature_c,
                validation_status="INVALID",
                evidence_label="INSUFFICIENT_EVIDENCE",
                messages=[f"Unsupported parameter_code '{code}' not present in AquaPlan canonical registry."],
            )
            results.append(res)
            excluded_items.append({"parameter_code": code, "reason": res.messages[0]})
            continue

        messages: list[str] = []
        status = "VALID"

        dedup_key = (code, sp)
        if dedup_key in seen_keys:
            status = "INVALID"
            messages.append(f"Duplicate measurement for parameter '{code}' at sampling_point '{sp}'.")
        seen_keys.add(dedup_key)

        if not _is_valid_iso_timestamp(ts):
            status = "INVALID"
            messages.append(f"Invalid ISO-8601 sampling_timestamp: {ts!r}.")

        if sp not in spec.applicable_sampling_points:
            status = "INVALID"
            messages.append(
                f"Sampling point '{sp}' is incompatible with parameter '{code}'. Allowed: {list(spec.applicable_sampling_points)}."
            )

        numeric_val: float | None = None
        if isinstance(item.value, bool) or item.value is None:
            status = "INVALID"
            messages.append("Measurement value is missing or boolean.")
        else:
            try:
                numeric_val = float(item.value)
                if not math.isfinite(numeric_val):
                    status = "INVALID"
                    messages.append(f"Non-finite numeric value detected ({item.value!r}); NaN and Inf are rejected.")
                    numeric_val = None
            except (ValueError, TypeError):
                status = "INVALID"
                messages.append(f"Non-numeric measurement value: {item.value!r}.")

        norm_val: float | None = None
        norm_unit: str | None = None
        conv_rule = "none"
        if item.unit is None or not str(item.unit).strip():
            status = "INVALID"
            messages.append("Unit is missing or ambiguous; units are never silently assumed.")
        else:
            unit_str = str(item.unit).strip()
            if unit_str in spec.prohibited_units:
                status = "INVALID"
                messages.append(f"Prohibited unit '{unit_str}' for '{code}': {spec.prohibited_units[unit_str]}")
            else:
                conv_spec = spec.accepted_units.get(unit_str)
                if conv_spec is None:
                    status = "INVALID"
                    messages.append(
                        f"Unrecognized unit '{unit_str}' for '{code}'. Accepted units: {list(spec.accepted_units.keys())}."
                    )
                elif numeric_val is not None:
                    norm_val = round(conv_spec.convert(numeric_val), 6)
                    norm_unit = conv_spec.canonical_unit
                    conv_rule = f"{conv_spec.rule_name} [{conv_spec.classification}: {conv_spec.formula_text}]"

                    # Special FNU / NTU semantic distinction:
                    # - Documented ISO 7027 FNU -> numerical 1:1 equivalence allowed with method-comparability note
                    # - Undocumented FNU -> numerical 1:1 retained with WARNING due to unverified optical method comparability
                    if code == "turbidity" and unit_str.upper() == "FNU":
                        has_iso7027_doc = bool(method_str and "iso 7027" in method_str.lower())
                        if has_iso7027_doc:
                            messages.append(
                                "Documented ISO 7027 nephelometric FNU accepted at numerical 1:1 equivalence to NTU; "
                                "note that 860 nm IR nephelometry (ISO 7027) and white-light nephelometry (US EPA 180.1) remain method-distinct on non-formazin suspensions."
                            )
                        else:
                            status = "WARNING"
                            messages.append(
                                "Undocumented FNU measurement lacks explicit ISO 7027 method metadata; numerical 1:1 mapping to NTU is retained with a measurement-method comparability warning."
                            )
                    elif conv_spec.classification == "CONDITIONAL":
                        messages.append(f"Conditional unit assumption ({unit_str} -> {norm_unit}): {conv_spec.assumption_note}")

        in_any_domain: bool | None = None
        domain_notes: list[str] = []
        if status != "INVALID" and norm_val is not None:
            if not (spec.physical_min <= norm_val <= spec.physical_max):
                status = "INVALID"
                messages.append(
                    f"Physically implausible value {norm_val} {norm_unit} outside physical bounds [{spec.physical_min}, {spec.physical_max}]."
                )
            else:
                if item.unit_verification_status.startswith("inferred_unverified"):
                    status = "WARNING"
                    messages.append(
                        f"Source unit metadata is '{item.unit_verification_status}'; retained with warning and flagged in uncertainty."
                    )

                matching_envelopes = [d for d in spec.dataset_domains if sp in d.sampling_points]
                if matching_envelopes:
                    outside_datasets: list[str] = []
                    inside_datasets: list[str] = []
                    for env in matching_envelopes:
                        if env.min_val <= norm_val <= env.max_val:
                            inside_datasets.append(env.dataset_code)
                        else:
                            outside_datasets.append(f"{env.dataset_code} [{env.min_val}, {env.max_val}]")
                    in_any_domain = len(inside_datasets) > 0
                    if outside_datasets:
                        if status == "VALID":
                            status = "WARNING"
                        note = (
                            f"Physically valid {norm_val} {norm_unit} at '{sp}' lies outside observed dataset domain(s): "
                            f"{', '.join(outside_datasets)} (within: {inside_datasets or 'none'}). "
                            "Dataset OOD flags inference boundaries only and does not imply unsafe water."
                        )
                        domain_notes.append(note)
                        messages.append(note)
                        out_of_domain_details.append({
                            "parameter_code": code,
                            "sampling_point": sp,
                            "value": norm_val,
                            "unit": norm_unit,
                            "outside_datasets": outside_datasets,
                            "inside_datasets": inside_datasets,
                        })

        ev_label = (
            "INFERRED_UNVERIFIED"
            if item.unit_verification_status.startswith("inferred_unverified")
            else ("LABORATORY_MEASURED" if "laboratory" in item.provenance_class else "MEASURED_OPERATIONAL")
        )
        if status == "INVALID":
            ev_label = "INSUFFICIENT_EVIDENCE"

        res = ValidatedMeasurementResult(
            parameter_code=code,
            display_name_en=spec.display_name_en,
            display_name_ar=spec.display_name_ar,
            original_value=item.value,
            original_unit=item.unit,
            normalized_value=norm_val if status != "INVALID" else None,
            normalized_unit=norm_unit if status != "INVALID" else None,
            conversion_rule=conv_rule,
            sampling_point=sp,
            sampling_timestamp=ts,
            measurement_method=method_str,
            reference_temperature_c=item.reference_temperature_c,
            validation_status=status,  # type: ignore[arg-type]
            evidence_label=ev_label,
            messages=messages,
            in_dataset_domain=in_any_domain,
            domain_note="; ".join(domain_notes) if domain_notes else None,
        )
        results.append(res)

        if status == "INVALID":
            excluded_items.append({"parameter_code": code, "sampling_point": sp, "reasons": messages})
        else:
            valid_by_param.setdefault(code, []).append(res)

    missing_params = sorted(set(PARAMETER_REGISTRY.keys()) - received_params)
    for m_code in missing_params:
        spec = PARAMETER_REGISTRY[m_code]
        results.append(
            ValidatedMeasurementResult(
                parameter_code=m_code,
                display_name_en=spec.display_name_en,
                display_name_ar=spec.display_name_ar,
                original_value=None,
                original_unit=None,
                normalized_value=None,
                normalized_unit=spec.canonical_unit,
                conversion_rule="not_applicable_missing",
                sampling_point=default_sampling_point,
                sampling_timestamp=default_timestamp,
                validation_status="MISSING",
                evidence_label="INSUFFICIENT_EVIDENCE",
                messages=["Measurement not provided in sample."],
            )
        )

    summary = {
        "received_parameters": sorted(received_params),
        "valid_or_warning_parameters": sorted(valid_by_param.keys()),
        "missing_parameters": missing_params,
        "excluded_measurements": excluded_items,
        "out_of_dataset_domain_details": out_of_domain_details,
    }
    return results, summary