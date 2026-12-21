"""Stage 4 tests: Deterministic physical-chemical treatment simulation & alternative comparison."""

from fastapi.testclient import TestClient
from backend.app.main import app
from backend.app.services.process_simulation import (
    SimulationScenarioInput,
    compare_treatment_alternatives,
    simulate_treatment_scenario,
)


def test_simulation_hydraulics_and_decree_182_compliance():
    low_dose = simulate_treatment_scenario(
        SimulationScenarioInput(
            scenario_id="underdose",
            label="Under-Dosed Case",
            inflow_m3_day=45000.0,
            raw_turbidity_ntu=35.0,
            temperature_c=22.0,
            ph=7.4,
            coagulant_dose_mg_l=4.0,
        )
    )
    optimal_dose = simulate_treatment_scenario(
        SimulationScenarioInput(
            scenario_id="balanced",
            label="Balanced Operating Dose",
            inflow_m3_day=45000.0,
            raw_turbidity_ntu=35.0,
            temperature_c=22.0,
            ph=7.4,
            coagulant_dose_mg_l=28.0,
        )
    )

    assert optimal_dose["process_outcomes"]["filtered_turbidity_ntu"] < low_dose["process_outcomes"]["filtered_turbidity_ntu"]
    assert optimal_dose["evaluation"]["compliant_decree_182_2025"] is True
    assert optimal_dose["evaluation"]["engineering_score"] > low_dose["evaluation"]["engineering_score"]


def test_compare_alternatives_api_endpoint():
    client = TestClient(app)
    resp = client.post(
        "/api/v1/simulation/compare",
        json={
            "scenarios": [
                {
                    "scenario_id": "alt_low",
                    "label": "Conservative Dose (15 mg/L)",
                    "inflow_m3_day": 42000,
                    "raw_turbidity_ntu": 25.0,
                    "temperature_c": 21.0,
                    "ph": 7.5,
                    "coagulant_dose_mg_l": 15.0,
                },
                {
                    "scenario_id": "alt_target",
                    "label": "Target Dose (28 mg/L)",
                    "inflow_m3_day": 42000,
                    "raw_turbidity_ntu": 25.0,
                    "temperature_c": 21.0,
                    "ph": 7.5,
                    "coagulant_dose_mg_l": 28.0,
                },
            ]
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["compared_count"] == 2
    assert body["recommended_scenario_id"] == "alt_target"


def test_constrained_opex_optimizer_endpoint():
    client = TestClient(app)
    resp = client.post(
        "/api/v1/simulation/optimize",
        json={
            "inflow_m3_day": 45000,
            "raw_turbidity_ntu": 40.0,
            "temperature_c": 22.0,
            "ph": 7.4,
            "target_filtered_turbidity_ntu": 0.85,
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["feasible"] is True
    opt = body["optimal_scenario"]
    assert opt["evaluation"]["compliant_decree_182_2025"] is True
    assert opt["process_outcomes"]["filtered_turbidity_ntu"] <= 0.85
    assert opt["cost_breakdown"]["cost_per_m3_egp"] > 0
    assert opt["chemical_dosing"]["chlorination"]["total_dose_mg_l"] > 0
