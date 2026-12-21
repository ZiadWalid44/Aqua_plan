# Stage 3 Verification & Test Report — AquaPlan (Final Scientific Clarification Patch)

## 1. Unchanged Runtime & Schema Anchors
- **Engine Version:** `stage3-v1.0.0` (unchanged)
- **Alembic Database Head:** `986a1d9a2401_0004_stage3_assessment_tables` (unchanged)

## 2. Targeted Scientific Clarification Tests (`backend/tests/test_stage3_assessment.py`)
- `test_fnu_documented_vs_undocumented_and_fau_prohibited`: Verifies documented ISO 7027 `FNU` numerical 1:1 equivalence with method-comparability note, undocumented `FNU` comparability warning, and `FAU` rejection.
- `test_tds_ec_optional_heuristic_outside_range_and_missing_metadata`: Verifies quantitative ratio abstention when temperature/reference temperature or TDS measurement method is missing, and confirms ratios outside `0.50–0.85` remain `VALID` and are reported strictly as an optional heuristic.
- `test_ph_continuous_hocl_kelvin_estimate_and_conditional_ammonia`: Verifies Kelvin temperature basis (`298.15 K`), dilute aqueous equilibrium estimate labeling, non-inference of CT/pathogen inactivation, and conditional ammonia-N qualification without chlorine demand or breakpoint dose calculation.