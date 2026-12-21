"""Stage 3 scientifically audited test suite: FNU/FAU semantics, TDS/EC heuristic, Morris Kelvin estimate, regulatory safety, and API."""

from __future__ import annotations

import pandas as pd
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.app.database.base import Base, get_db
from backend.app.main import app
from backend.app.schemas.assessment import EvaluateRequest, MeasurementInput, SampleSubmissionRequest
from backend.app.services.assessment.orchestrator import run_assessment
from backend.app.services.assessment.validation_service import validate_sample_measurements
from backend.app.services.ingestion_engine import approve_warning_measurement, ingest_dataframe


@pytest.fixture()
def db_session():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    SessionLocal = sessionmaker(bind=engine)
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# --- 1. FNU / NTU / FAU Semantics Tests ---
def test_fnu_documented_vs_undocumented_and_fau_prohibited():
    # Documented ISO 7027 FNU -> VALID numerical 1:1 with method-comparability note
    val_doc, _ = validate_sample_measurements(
        [
            MeasurementInput(
                parameter_code="turbidity",
                value=15.0,
                unit="FNU",
                sampling_point="raw_intake",
                measurement_method="ISO 7027 nephelometric 860 nm",
            )
        ],
        default_sampling_point="raw_intake",
    )
    t_doc = next(m for m in val_doc if m.parameter_code == "turbidity")
    assert t_doc.validation_status == "VALID"
    assert t_doc.normalized_value == 15.0
    assert t_doc.normalized_unit == "NTU"
    assert any("ISO 7027" in msg and "method-distinct" in msg for msg in t_doc.messages)

    # Undocumented FNU -> WARNING due to unverified optical method comparability
    val_undoc, _ = validate_sample_measurements(
        [
            MeasurementInput(
                parameter_code="turbidity",
                value=15.0,
                unit="FNU",
                sampling_point="raw_intake",
            )
        ],
        default_sampling_point="raw_intake",
    )
    t_undoc = next(m for m in val_undoc if m.parameter_code == "turbidity")
    assert t_undoc.validation_status == "WARNING"
    assert t_undoc.normalized_value == 15.0
    assert any("comparability warning" in msg for msg in t_undoc.messages)

    # FAU -> INVALID (never interchangeable with NTU/FNU)
    val_fau, _ = validate_sample_measurements(
        [
            MeasurementInput(
                parameter_code="turbidity",
                value=15.0,
                unit="FAU",
                sampling_point="raw_intake",
            )
        ],
        default_sampling_point="raw_intake",
    )
    t_fau = next(m for m in val_fau if m.parameter_code == "turbidity")
    assert t_fau.validation_status == "INVALID"
    assert t_fau.normalized_value is None
    assert any("Formazin Attenuation Units (FAU" in msg for msg in t_fau.messages)


# --- 2. Unit & Chemical Semantics Tests ---
def test_unit_conversions_and_chemical_semantics():
    items = [
        MeasurementInput(parameter_code="temperature", value=298.15, unit="K", sampling_point="raw_intake"),
        MeasurementInput(parameter_code="conductivity", value=0.5, unit="mS/cm", sampling_point="raw_intake"),
        MeasurementInput(parameter_code="ammonia_nitrogen", value=0.60794, unit="mg/L_as_NH3", sampling_point="raw_intake"),
        MeasurementInput(parameter_code="tds", value=250.0, unit="ppm", sampling_point="raw_intake"),
        MeasurementInput(parameter_code="turbidity", value=12.0, unit="mg/L", sampling_point="raw_intake"),
        MeasurementInput(parameter_code="chlorine_dose", value=2.5, unit="mg/L", sampling_point="treated_outlet"),
    ]
    validated, _ = validate_sample_measurements(items, default_sampling_point="raw_intake")
    by_code = {v.parameter_code: v for v in validated}

    assert by_code["temperature"].validation_status == "VALID"
    assert by_code["temperature"].normalized_value == 25.0
    assert by_code["temperature"].normalized_unit == "C"

    assert by_code["conductivity"].validation_status == "VALID"
    assert by_code["conductivity"].normalized_value == 500.0
    assert by_code["conductivity"].normalized_unit == "uS/cm"

    assert by_code["ammonia_nitrogen"].validation_status == "VALID"
    assert by_code["ammonia_nitrogen"].normalized_value == pytest.approx(0.5, abs=1e-4)
    assert by_code["ammonia_nitrogen"].normalized_unit == "mg/L_as_N"

    assert by_code["tds"].validation_status == "VALID"
    assert by_code["tds"].normalized_value == 250.0
    assert "CONDITIONAL" in by_code["tds"].conversion_rule

    assert by_code["turbidity"].validation_status == "INVALID"
    assert by_code["chlorine_dose"].validation_status == "INVALID"


def test_validation_nan_inf_implausible_duplicates_and_sampling_mismatch():
    items = [
        MeasurementInput(parameter_code="ph", value=float("nan"), unit="pH_units", sampling_point="treated_outlet"),
        MeasurementInput(parameter_code="turbidity", value=float("inf"), unit="NTU", sampling_point="treated_outlet"),
        MeasurementInput(parameter_code="temperature", value=120.0, unit="C", sampling_point="treated_outlet"),
        MeasurementInput(parameter_code="alkalinity", value=100.0, unit="mg/L_as_CaCO3", sampling_point="treated_outlet"),
        MeasurementInput(parameter_code="alkalinity", value=102.0, unit="mg/L_as_CaCO3", sampling_point="treated_outlet"),
        MeasurementInput(parameter_code="ammonia_nitrogen", value=0.1, unit="mg/L_as_N", sampling_point="distribution_network"),
    ]
    validated, _ = validate_sample_measurements(items, default_sampling_point="treated_outlet")
    alk_rows = [v for v in validated if v.parameter_code == "alkalinity"]
    assert alk_rows[0].validation_status == "VALID"
    assert alk_rows[1].validation_status == "INVALID"

    by_code = {v.parameter_code: v for v in validated if v.parameter_code != "alkalinity"}
    assert by_code["ph"].validation_status == "INVALID"
    assert by_code["turbidity"].validation_status == "INVALID"
    assert by_code["temperature"].validation_status == "INVALID"
    assert by_code["ammonia_nitrogen"].validation_status == "INVALID"


# --- 3. TDS / EC Optional Heuristic & Missing Metadata Adversarial Tests ---
def test_tds_ec_optional_heuristic_outside_range_and_missing_metadata(db_session):
    # Case A: Missing temperature/reference temperature and TDS method -> abstains from quantitative ratio
    rep_missing_meta = run_assessment(
        db_session,
        EvaluateRequest(
            sample=SampleSubmissionRequest(
                sampling_point="treated_outlet",
                measurements=[
                    MeasurementInput(parameter_code="tds", value=325.0, unit="mg/L"),
                    MeasurementInput(parameter_code="conductivity", value=500.0, unit="uS/cm"),
                ],
            )
        ),
    )
    ionic_missing = next(r for r in rep_missing_meta.engineering_interpretations if r.rule_id == "ENG-IONIC-001")
    assert ionic_missing.evidence_classification == "INSUFFICIENT_EVIDENCE"
    assert "withheld" in ionic_missing.explanation_en

    # Case B: Ratio outside 0.50-0.85 (e.g., 475 / 500 = 0.95) WITH documented temp & method ->
    # Measurements remain VALID and ratio is reported as an optional heuristic without invalidating or inferring ions
    rep_outside_band = run_assessment(
        db_session,
        EvaluateRequest(
            sample=SampleSubmissionRequest(
                sampling_point="treated_outlet",
                measurements=[
                    MeasurementInput(
                        parameter_code="tds",
                        value=475.0,
                        unit="mg/L",
                        measurement_method="Gravimetric evaporation at 180 C (APHA 2540C)",
                    ),
                    MeasurementInput(
                        parameter_code="conductivity",
                        value=500.0,
                        unit="uS/cm",
                        reference_temperature_c=25.0,
                    ),
                ],
            )
        ),
    )
    tds_val = next(m for m in rep_outside_band.measurement_validation if m.parameter_code == "tds")
    ec_val = next(m for m in rep_outside_band.measurement_validation if m.parameter_code == "conductivity")
    assert tds_val.validation_status == "VALID"
    assert ec_val.validation_status == "VALID"

    ionic_outside = next(r for r in rep_outside_band.engineering_interpretations if r.rule_id == "ENG-IONIC-001")
    assert ionic_outside.triggering_measurements["optional_heuristic_tds_to_ec_ratio"] == 0.95
    assert ionic_outside.triggering_measurements["within_optional_0_50_to_0_85_heuristic"] is False
    assert "measurements remain valid" in ionic_outside.explanation_en
    assert "never infers dissolved-ion identity or regulatory compliance" in ionic_outside.limitations_en


# --- 4. HOCl/OCl- Dilute Aqueous Kelvin Estimate & Conditional Ammonia Tests ---
def test_ph_continuous_hocl_kelvin_estimate_and_conditional_ammonia(db_session):
    fractions = []
    for ph_val in [7.9, 8.0, 8.1]:
        rep = run_assessment(
            db_session,
            EvaluateRequest(
                sample=SampleSubmissionRequest(
                    sampling_point="treated_outlet",
                    measurements=[
                        MeasurementInput(parameter_code="ph", value=ph_val, unit="pH_units"),
                        MeasurementInput(parameter_code="chlorine_residual", value=1.0, unit="mg/L"),
                        MeasurementInput(parameter_code="temperature", value=25.0, unit="C"),
                    ],
                )
            ),
        )
        rule = next(r for r in rep.engineering_interpretations if r.rule_id == "ENG-PH-DISINF-001")
        assert rule.triggering_measurements["absolute_temperature_K"] == 298.15
        assert "dilute aqueous equilibrium approximation" in rule.explanation_en
        assert "theoretical equilibrium estimate rather than a direct species measurement" in rule.explanation_en
        assert "never implies CT compliance, pathogen inactivation, or potable-water safety" in rule.limitations_en
        fractions.append(rule.explanation_en)

    assert "30.2%" in fractions[0]
    assert "25.6%" in fractions[1]
    assert "21.5%" in fractions[2]

    # Ammonia without chlorine evidence must be explicitly qualified as conditional and never compute demand/breakpoint
    rep_nh3_no_cl = run_assessment(
        db_session,
        EvaluateRequest(
            sample=SampleSubmissionRequest(
                sampling_point="raw_intake",
                measurements=[MeasurementInput(parameter_code="ammonia_nitrogen", value=0.25, unit="mg/L_as_N")],
            )
        ),
    )
    nh3_rule = next(r for r in rep_nh3_no_cl.engineering_interpretations if r.rule_id == "ENG-NH3-CHLOR-001")
    assert nh3_rule.triggering_measurements["chlorine_evidence_present"] is False
    assert "conditionally only if chlorination is practiced downstream" in nh3_rule.explanation_en
    assert "Does not calculate chlorine demand or breakpoint chlorine dose" in nh3_rule.limitations_en


# --- 5. Turbidity Domain Separation & Temperature Continuous Context Tests ---
def test_turbidity_around_43_71_ntu_separates_ds001_domain_from_physical_validity(db_session):
    for turb_val, expect_outside_ds001 in [(43.70, False), (43.71, False), (43.72, True)]:
        rep = run_assessment(
            db_session,
            EvaluateRequest(
                sample=SampleSubmissionRequest(
                    sampling_point="raw_intake",
                    measurements=[MeasurementInput(parameter_code="turbidity", value=turb_val, unit="NTU")],
                )
            ),
        )
        turb_res = next(m for m in rep.measurement_validation if m.parameter_code == "turbidity")
        assert turb_res.validation_status in {"VALID", "WARNING"}
        assert turb_res.in_dataset_domain is True
        if expect_outside_ds001:
            assert turb_res.domain_note is not None and "DS-001" in turb_res.domain_note
            assert rep.assessment_state == "OUT_OF_DOMAIN"
        else:
            assert turb_res.domain_note is None


def test_temperature_around_10_and_30_c_no_binary_cutoff(db_session):
    for temp_val in [9.9, 10.0, 30.0, 30.1]:
        rep = run_assessment(
            db_session,
            EvaluateRequest(
                sample=SampleSubmissionRequest(
                    sampling_point="raw_intake",
                    measurements=[MeasurementInput(parameter_code="temperature", value=temp_val, unit="C")],
                )
            ),
        )
        t_rule = next(r for r in rep.engineering_interpretations if r.rule_id == "ENG-TEMP-KIN-001")
        assert str(temp_val) in t_rule.explanation_en
        assert "without arbitrary binary cutoffs" in t_rule.limitations_en


# --- 6. Regulatory, Stage 2 Isolation & API Contract Tests ---
def test_regulatory_ph_compliant_non_compliant_and_pending_ocr_not_assessed(db_session):
    rep_ok = run_assessment(
        db_session,
        EvaluateRequest(
            sample=SampleSubmissionRequest(
                sampling_point="treated_outlet",
                measurements=[
                    MeasurementInput(parameter_code="ph", value=7.4, unit="pH_units"),
                    MeasurementInput(parameter_code="turbidity", value=0.4, unit="NTU"),
                    MeasurementInput(parameter_code="chlorine_residual", value=1.1, unit="mg/L"),
                ],
            )
        ),
    )
    reg_map = {r.parameter_code: r for r in rep_ok.regulatory_assessment}
    assert reg_map["final_ph"].status == "COMPLIANT"
    assert reg_map["final_turbidity_ntu"].status == "NOT_ASSESSED"
    assert reg_map["free_chlorine_mg_l"].status == "NOT_ASSESSED"
    assert reg_map["residual_aluminum_mg_l"].status == "NOT_ASSESSED"

    with pytest.raises(ValueError, match="EGY_DECREE_458_2007_HISTORICAL"):
        run_assessment(
            db_session,
            EvaluateRequest(
                regulatory_profile="EGY_DECREE_458_2007_HISTORICAL",
                sample=SampleSubmissionRequest(
                    sampling_point="treated_outlet",
                    measurements=[MeasurementInput(parameter_code="ph", value=7.4, unit="pH_units")],
                ),
            ),
        )


def test_stage2_warning_isolation_enforced_in_stage3_evaluation(db_session):
    df = pd.DataFrame([
        {
            "Date": "2022-05-01",
            "(°C)_raw": 22.0,
            "(°C)_final": 22.0,
            "Turb(NTU)_raw": 25.0,
            "Turb(NTU)_final": 150.0,
            "Al_raw": 0.1,
            "Al_final": 0.05,
            "TDS_raw": 300.0,
            "TDS_final": 305.0,
            "pH_raw": 7.8,
            "pH_final": 7.6,
            "Chlorine_raw": 0.0,
            "Chlorine_final": 1.2,
            "Alkalinity_raw": 120.0,
            "Alkalinity_final": 115.0,
            "Cond(us/cm)_raw": 450.0,
            "Cond(us/cm)_final": 460.0,
        }
    ])
    ingest_dataframe(
        db_session,
        df,
        dataset_code="DS-005",
        source_filename="warn_test.xlsx",
        source_path="data/raw/warn_test.xlsx",
        file_sha256="e" * 64,
        sheet_name="Sheet1",
    )
    with pytest.raises(PermissionError, match="EXCLUDED_WARNING_UNAPPROVED"):
        run_assessment(db_session, EvaluateRequest(stage2_measurement_id=1))

    approve_warning_measurement(db_session, 1, approved_by="lead_engineer", approval_note="Sensor spike reviewed")
    rep = run_assessment(
        db_session,
        EvaluateRequest(
            stage2_measurement_id=1,
            include_approved_warning=True,
            warning_approval_actor="lead_engineer",
        ),
    )
    assert rep.report_id.startswith("RPT-")


def test_api_v1_assessment_endpoints(db_session):
    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    client = TestClient(app)

    try:
        assert client.get("/api/v1/assessment/parameters").status_code == 200
        assert client.get("/api/v1/assessment/rules").status_code == 200
        assert client.get("/api/v1/assessment/regulatory-profiles").status_code == 200

        s_res = client.post(
            "/api/v1/assessment/samples",
            json={
                "station_id": "test_station",
                "sampling_point": "treated_outlet",
                "measurements": [{"parameter_code": "ph", "value": 7.3, "unit": "pH_units"}],
            },
        )
        assert s_res.status_code == 200
        sample_code = s_res.json()["sample_code"]

        e_res = client.post("/api/v1/assessment/evaluate", json={"sample_code": sample_code})
        assert e_res.status_code == 200
        report_id = e_res.json()["report_id"]

        g_res = client.get(f"/api/v1/assessment/reports/{report_id}")
        assert g_res.status_code == 200
        assert g_res.json()["report_id"] == report_id
    finally:
        app.dependency_overrides.clear()