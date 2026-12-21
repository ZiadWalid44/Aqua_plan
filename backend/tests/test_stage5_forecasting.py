"""Comprehensive Stage 5 test suite: DS-001 forecasting, conformal uncertainty, API, and offline runtime."""

from __future__ import annotations

import json
from pathlib import Path
import shutil
import socket

from fastapi.testclient import TestClient
import numpy as np
import pytest

from backend.app.core.config import Settings
from backend.app.database.base import Base, get_db
from backend.app.database.stage5_models import ForecastAuditRecord
from backend.app.main import create_app
from intelligence.prediction_models.ds001_forecaster import (
    DS001ForecastingEngine,
    ModelArtifactError,
    RECURSIVE_RF_FEATURE_ORDER,
    RawWaterInputs,
    WF6_FEATURE_ORDER,
    prepare_origin_dosage_lag_features,
    prepare_wf6_features,
)
from intelligence.uncertainty.conformal_intervals import (
    CalibrationArtifactError,
    ConformalUncertaintyService,
)
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

REPO_ROOT = Path(__file__).resolve().parents[2]
MODELS_ROOT = REPO_ROOT / "models"

SAMPLE_HISTORY_30 = [
    60.1, 61.0, 59.8, 60.5, 61.2, 62.0, 61.5, 60.9, 61.8, 62.4,
    63.0, 62.7, 63.1, 62.9, 63.5, 64.0, 63.8, 64.2, 64.5, 63.9,
    64.1, 64.8, 65.0, 64.6, 65.2, 65.5, 65.1, 64.9, 65.4, 65.8,
]

SAMPLE_RAW_WATER = RawWaterInputs(
    water_temperature=21.5,
    inflow=135000.0,
    turbidity=18.4,
    ph=7.9,
    ammonia_nitrogen=0.18,
    pre_ozonation=0.66,
)


def make_test_client(tmp_path: Path, models_dir: Path = MODELS_ROOT) -> TestClient:
    db_file = tmp_path / "stage5_test.db"
    engine = create_engine(f"sqlite:///{db_file.as_posix()}", connect_args={"check_same_thread": False})
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    settings = Settings(
        environment="test",
        storage_root=tmp_path / "storage",
        models_root=models_dir,
        data_root=REPO_ROOT / "data",
        frontend_dist_dir=REPO_ROOT / "frontend" / "dist",
    )
    app = create_app(settings_override=settings)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    return TestClient(app)


# -----------------------------------------------------------------------------
# 1. Model & Feature Engineering Tests
# -----------------------------------------------------------------------------
def test_wf6_feature_ordering_and_lag_calculations():
    df_feat = prepare_wf6_features(
        raw_water=SAMPLE_RAW_WATER,
        dosage_history_through_t_minus_1=SAMPLE_HISTORY_30,
        turbidity_t_minus_1=19.1,
        inflow_t_minus_1=136200.0,
    )
    assert list(df_feat.columns) == WF6_FEATURE_ORDER
    assert len(df_feat.columns) == 11
    row = df_feat.iloc[0]
    assert np.isclose(row["Coagulant_Dosage_lag1"], SAMPLE_HISTORY_30[-1])
    assert np.isclose(row["Coagulant_Dosage_roll7_mean"], np.mean(SAMPLE_HISTORY_30[-7:]))
    assert np.isclose(row["Coagulant_Dosage_roll30_mean"], np.mean(SAMPLE_HISTORY_30[-30:]))
    assert np.isclose(row["Turbidity_lag1"], 19.1)
    assert np.isclose(row["Inflow_lag1"], 136200.0)


def test_origin_dosage_lag_feature_ordering_and_no_future_leakage():
    df_orig = prepare_origin_dosage_lag_features(SAMPLE_HISTORY_30)
    assert list(df_orig.columns) == RECURSIVE_RF_FEATURE_ORDER
    assert len(df_orig.columns) == 5
    row = df_orig.iloc[0]
    assert np.isclose(row["Dosage_lag0"], SAMPLE_HISTORY_30[-1])
    assert np.isclose(row["Dosage_lag1"], SAMPLE_HISTORY_30[-2])
    assert np.isclose(row["Dosage_diff1"], SAMPLE_HISTORY_30[-1] - SAMPLE_HISTORY_30[-2])
    assert np.isclose(row["Dosage_roll7_mean"], np.mean(SAMPLE_HISTORY_30[-7:]))
    assert np.isclose(row["Dosage_roll30_mean"], np.mean(SAMPLE_HISTORY_30[-30:]))


def test_missing_or_short_history_rejected():
    with pytest.raises(ValueError, match="At least 30"):
        prepare_wf6_features(
            raw_water=SAMPLE_RAW_WATER,
            dosage_history_through_t_minus_1=SAMPLE_HISTORY_30[:15],
            turbidity_t_minus_1=19.0,
            inflow_t_minus_1=135000.0,
        )


def test_recursive_forecast_feeds_predictions_not_future_truth():
    engine = DS001ForecastingEngine(models_root=MODELS_ROOT)
    outs = engine.predict_recursive_horizons(
        dosage_history_through_origin=SAMPLE_HISTORY_30,
        horizons=[1, 3, 7],
        confidence_level=0.90,
    )
    assert [o.horizon_days for o in outs] == [1, 3, 7]
    for o in outs:
        assert o.input_availability["future_raw_water_available"] is False
        assert o.input_availability["intermediate_actual_dosages_used"] is False
        assert o.interval.lower_bound < o.point_prediction < o.interval.upper_bound
    # Interval half-width must widen with horizon degradation (H=1 < H=3 < H=7)
    assert outs[0].interval.half_width_q < outs[1].interval.half_width_q < outs[2].interval.half_width_q


# -----------------------------------------------------------------------------
# 2. Uncertainty Layer Tests
# -----------------------------------------------------------------------------
def test_conformal_quantile_selection_and_arithmetic():
    cal_path = MODELS_ROOT / "trained" / "ds001" / "exp003_conformal_calibration_v1.json"
    svc = ConformalUncertaintyService(cal_path)
    res_h3_90 = svc.compute_interval(
        point_prediction=65.0,
        method_key="exp003_recursive_rf",
        horizon_days=3,
        confidence_level=0.90,
    )
    assert np.isclose(res_h3_90.half_width_q, 8.6366, atol=1e-3)
    assert np.isclose(res_h3_90.lower_bound, 65.0 - res_h3_90.half_width_q, atol=1e-4)
    assert np.isclose(res_h3_90.upper_bound, 65.0 + res_h3_90.half_width_q, atol=1e-4)
    assert res_h3_90.adaptive_conformal_enabled is False


def test_uncertainty_rejects_unsupported_horizon_confidence_and_adaptive_flag():
    cal_path = MODELS_ROOT / "trained" / "ds001" / "exp003_conformal_calibration_v1.json"
    svc = ConformalUncertaintyService(cal_path)

    with pytest.raises(ValueError, match="Unsupported horizon_days"):
        svc.compute_interval(65.0, "exp003_recursive_rf", horizon_days=5, confidence_level=0.90)

    with pytest.raises(ValueError, match="Unsupported confidence_level"):
        svc.compute_interval(65.0, "exp003_recursive_rf", horizon_days=1, confidence_level=0.99)

    with pytest.raises(ValueError, match="Adaptive Conformal Inference"):
        svc.compute_interval(65.0, "exp003_recursive_rf", horizon_days=1, confidence_level=0.90, use_adaptive_calibration=True)


def test_missing_calibration_artifact_raises_clear_error(tmp_path: Path):
    svc = ConformalUncertaintyService(tmp_path / "nonexistent_cal.json")
    with pytest.raises(CalibrationArtifactError, match="missing"):
        svc.compute_interval(65.0, "exp003_recursive_rf", horizon_days=1, confidence_level=0.90)


# -----------------------------------------------------------------------------
# 3. API Endpoint & Persistence Tests
# -----------------------------------------------------------------------------
def test_api_sequential_recursive_persistence_and_routing(tmp_path: Path):
    client = make_test_client(tmp_path)

    # Metadata endpoint (no local filesystem paths leaked)
    meta_resp = client.get("/api/v1/forecast/metadata")
    assert meta_resp.status_code == 200
    meta_json = meta_resp.json()
    assert "artifact_relpath" not in json.dumps(meta_json)
    assert meta_json["dataset"]["target_unit"] == "dataset_units_unverified"

    # Sequential WF-6 endpoint
    seq_resp = client.post(
        "/api/v1/forecast/sequential",
        json={
            "raw_water": {
                "water_temperature": 21.5,
                "inflow": 135000.0,
                "turbidity": 18.4,
                "ph": 7.9,
                "ammonia_nitrogen": 0.18,
                "pre_ozonation": 0.66,
            },
            "dosage_history": SAMPLE_HISTORY_30,
            "turbidity_lag1": 19.1,
            "inflow_lag1": 136200.0,
            "confidence_level": 0.90,
        },
    )
    assert seq_resp.status_code == 200
    seq_data = seq_resp.json()
    assert seq_data["method"] == "wf6_sequential_rf"
    assert seq_data["horizon_days"] == 1
    assert seq_data["is_optimal_or_safe_dose"] is False
    assert seq_data["prediction_interval"]["is_safety_limit"] is False
    assert seq_data["target_unit"] == "dataset_units_unverified"

    # Recursive multi-horizon endpoint
    rec_resp = client.post(
        "/api/v1/forecast/recursive",
        json={
            "dosage_history": SAMPLE_HISTORY_30,
            "horizons": [1, 3, 7],
            "confidence_level": 0.90,
        },
    )
    assert rec_resp.status_code == 200
    rec_data = rec_resp.json()
    assert len(rec_data["forecasts"]) == 3
    assert [f["horizon_days"] for f in rec_data["forecasts"]] == [1, 3, 7]

    # Persistence baseline endpoint (marked as non-ML reference)
    pers_resp = client.post(
        "/api/v1/forecast/persistence",
        json={
            "last_known_dosage": 65.8,
            "horizons": [1, 3, 7],
            "confidence_level": 0.90,
        },
    )
    assert pers_resp.status_code == 200
    pers_data = pers_resp.json()
    assert pers_data["is_trained_ml_model"] is False
    assert all(f["prediction"] == 65.8 for f in pers_data["forecasts"])

    # Invalid payload (short dosage history)
    bad_resp = client.post(
        "/api/v1/forecast/recursive",
        json={"dosage_history": [60.0, 61.0], "horizons": [1]},
    )
    assert bad_resp.status_code == 422

    # Audit history persisted cleanly
    hist_resp = client.get("/api/v1/forecast/history")
    assert hist_resp.status_code == 200
    assert hist_resp.json()["count"] == 7


def test_api_returns_503_when_local_model_artifact_missing(tmp_path: Path):
    empty_models = tmp_path / "empty_models"
    empty_models.mkdir()
    client = make_test_client(tmp_path, models_dir=empty_models)
    resp = client.post(
        "/api/v1/forecast/recursive",
        json={"dosage_history": SAMPLE_HISTORY_30, "horizons": [1]},
    )
    assert resp.status_code == 503
    assert "missing" in json.dumps(resp.json()).lower()


# -----------------------------------------------------------------------------
# 4. Meaningful Offline Smoke Test (Blocks All Outbound Network Sockets)
# -----------------------------------------------------------------------------
def test_offline_smoke_inference_without_network(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    def deny_network(*args, **kwargs):
        raise OSError("Outbound network access is disabled in offline-first mode.")

    monkeypatch.setattr(socket, "create_connection", deny_network)

    client = make_test_client(tmp_path)
    resp = client.post(
        "/api/v1/forecast/route",
        json={
            "horizon_days": 3,
            "dosage_history": SAMPLE_HISTORY_30,
            "confidence_level": 0.90,
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["method"] == "exp003_recursive_rf"
    assert body["horizon_days"] == 3
    assert body["prediction_interval"]["lower_bound"] < body["prediction"] < body["prediction_interval"]["upper_bound"]

