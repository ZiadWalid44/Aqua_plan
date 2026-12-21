"""Modular offline forecasting engine for AquaPlan DS-001 (EXP002 & EXP003).

Supports:
  1. WF-6 Sequential Daily Operational Tracking (H=1, 11 features, RandomForest n_estimators=300, min_samples_leaf=2)
  2. EXP003 Recursive Forecasting (H=1, 3, 7, 5 dosage-lag features, recursive rollout without future leakage)
  3. Persistence Baseline (y_hat(t+H) = y(t), non-ML reference benchmark)
  4. Explicit, transparent routing policy without silent method switching.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import json
import math
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd

from intelligence.uncertainty.conformal_intervals import (
    ConformalIntervalResult,
    ConformalUncertaintyService,
)


class ModelArtifactError(RuntimeError):
    """Raised when local serialized model artifacts are missing or invalid."""


WF6_FEATURE_ORDER = [
    "Water Temperature",
    "Inflow",
    "Turbidity",
    "pH",
    "Ammonia Nitrogen",
    "Pre-ozonation",
    "Coagulant_Dosage_lag1",
    "Coagulant_Dosage_roll7_mean",
    "Coagulant_Dosage_roll30_mean",
    "Turbidity_lag1",
    "Inflow_lag1",
]

RECURSIVE_RF_FEATURE_ORDER = [
    "Dosage_lag0",
    "Dosage_lag1",
    "Dosage_diff1",
    "Dosage_roll7_mean",
    "Dosage_roll30_mean",
]

BASE_WARNINGS = [
    "Historical dosage estimate only (DS-001 dataset units); NOT an optimal or safe treatment dose.",
    "Coagulant chemical species and physical concentration units in DS-001 remain unverified; do not assume mg/L.",
    "Conformal intervals are empirical historical dispersion bounds, NOT engineering safety limits or regulatory tolerances.",
    "Static conformal calibration does not guarantee nominal coverage across abrupt operating regime shifts (e.g., post-2024-07-01 drift).",
    "DS-001 originates from a single full-scale plant outside Egypt and lacks Egypt-specific validation; qualified engineering review is mandatory.",
]


@dataclass(frozen=True)
class RawWaterInputs:
    water_temperature: float
    inflow: float
    turbidity: float
    ph: float
    ammonia_nitrogen: float
    pre_ozonation: float


@dataclass(frozen=True)
class ForecastOutput:
    method_key: str
    method_label: str
    is_trained_ml_model: bool
    model_id: str
    model_version: str
    experiment_id: str
    horizon_days: int
    point_prediction: float
    target_unit: str
    interval: ConformalIntervalResult
    routing_reason: str
    input_availability: dict[str, Any]
    feature_values_used: dict[str, float]
    warnings: list[str]
    limitations: list[str]
    generated_at: str


def _validate_finite_positive(name: str, val: float, allow_zero: bool = False) -> float:
    if val is None or isinstance(val, bool) or not isinstance(val, (int, float)):
        raise ValueError(f"Invalid numeric value for '{name}'.")
    fval = float(val)
    if not math.isfinite(fval):
        raise ValueError(f"Non-finite numeric value for '{name}'.")
    if allow_zero:
        if fval < 0.0:
            raise ValueError(f"'{name}' must be >= 0 (received {fval}).")
    else:
        if fval <= 0.0:
            raise ValueError(f"'{name}' must be > 0 (received {fval}).")
    return fval


def _validate_dosage_history(dosage_history: list[float], min_length: int = 30) -> list[float]:
    if not isinstance(dosage_history, list) or len(dosage_history) < min_length:
        actual_len = len(dosage_history) if isinstance(dosage_history, list) else 0
        raise ValueError(
            f"At least {min_length} consecutive daily historical Coagulant Dosage records "
            f"(ordered oldest to most recent) are required; received {actual_len}."
        )
    cleaned: list[float] = []
    for idx, item in enumerate(dosage_history):
        cleaned.append(_validate_finite_positive(f"dosage_history[{idx}]", item, allow_zero=False))
    return cleaned


def prepare_wf6_features(
    raw_water: RawWaterInputs,
    dosage_history_through_t_minus_1: list[float],
    turbidity_t_minus_1: float,
    inflow_t_minus_1: float,
) -> pd.DataFrame:
    """Constructs the exact 11-feature EXP002 WF-6 row vector in verified column order."""
    hist = _validate_dosage_history(dosage_history_through_t_minus_1, min_length=30)

    wt = _validate_finite_positive("water_temperature", raw_water.water_temperature, allow_zero=False)
    inf_t = _validate_finite_positive("inflow", raw_water.inflow, allow_zero=False)
    turb_t = _validate_finite_positive("turbidity", raw_water.turbidity, allow_zero=True)
    ph_t = _validate_finite_positive("ph", raw_water.ph, allow_zero=False)
    if not (4.0 <= ph_t <= 11.0):
        raise ValueError(f"'ph' must be within physical water range [4.0, 11.0] (received {ph_t}).")
    nh3_t = _validate_finite_positive("ammonia_nitrogen", raw_water.ammonia_nitrogen, allow_zero=True)
    preoz_t = _validate_finite_positive("pre_ozonation", raw_water.pre_ozonation, allow_zero=True)

    turb_lag1 = _validate_finite_positive("turbidity_lag1", turbidity_t_minus_1, allow_zero=True)
    inf_lag1 = _validate_finite_positive("inflow_lag1", inflow_t_minus_1, allow_zero=False)

    # Strictly historical dosage aggregations (through t-1)
    lag1 = float(hist[-1])
    roll7 = float(np.mean(hist[-7:]))
    roll30 = float(np.mean(hist[-30:]))

    row_values = [
        wt,
        inf_t,
        turb_t,
        ph_t,
        nh3_t,
        preoz_t,
        lag1,
        roll7,
        roll30,
        turb_lag1,
        inf_lag1,
    ]
    return pd.DataFrame([row_values], columns=WF6_FEATURE_ORDER)


def prepare_origin_dosage_lag_features(dosage_history_through_origin: list[float]) -> pd.DataFrame:
    """Constructs the exact 5-feature EXP003 origin vector from historical dosages through origin day t."""
    hist = _validate_dosage_history(dosage_history_through_origin, min_length=30)
    lag0 = float(hist[-1])
    lag1 = float(hist[-2])
    diff1 = lag0 - lag1
    roll7 = float(np.mean(hist[-7:]))
    roll30 = float(np.mean(hist[-30:]))
    return pd.DataFrame([[lag0, lag1, diff1, roll7, roll30]], columns=RECURSIVE_RF_FEATURE_ORDER)


class DS001ForecastingEngine:
    """Offline-first forecasting engine backed strictly by local serialized artifacts."""

    def __init__(self, models_root: Path) -> None:
        self.models_root = Path(models_root)
        self.artifact_dir = self.models_root / "trained" / "ds001"
        self.registry_path = self.models_root / "model_registry" / "ds001_registry.json"
        self.wf6_path = self.artifact_dir / "wf6_random_forest_v1.joblib"
        self.recursive_rf_path = self.artifact_dir / "exp003_recursive_rf_v1.joblib"
        self.calibration_path = self.artifact_dir / "exp003_conformal_calibration_v1.json"

        self._wf6_model: Any | None = None
        self._recursive_rf_model: Any | None = None
        self._registry: dict[str, Any] | None = None
        self.uncertainty_service = ConformalUncertaintyService(self.calibration_path)

    def _load_wf6(self) -> Any:
        if self._wf6_model is not None:
            return self._wf6_model
        if not self.wf6_path.is_file():
            raise ModelArtifactError(
                "Local WF-6 sequential model artifact is missing. Run offline setup (scripts/build_ds001_artifacts.py)."
            )
        try:
            self._wf6_model = joblib.load(self.wf6_path)
        except Exception as exc:
            raise ModelArtifactError("Local WF-6 model artifact could not be loaded.") from exc
        return self._wf6_model

    def _load_recursive_rf(self) -> Any:
        if self._recursive_rf_model is not None:
            return self._recursive_rf_model
        if not self.recursive_rf_path.is_file():
            raise ModelArtifactError(
                "Local EXP003 Recursive RF model artifact is missing. Run offline setup (scripts/build_ds001_artifacts.py)."
            )
        try:
            self._recursive_rf_model = joblib.load(self.recursive_rf_path)
        except Exception as exc:
            raise ModelArtifactError("Local EXP003 Recursive RF model artifact could not be loaded.") from exc
        return self._recursive_rf_model

    def get_registry_metadata(self) -> dict[str, Any]:
        if self._registry is None:
            if not self.registry_path.is_file():
                raise ModelArtifactError("Local DS-001 model registry metadata is missing.")
            self._registry = json.loads(self.registry_path.read_text(encoding="utf-8"))
        # Strip internal filesystem paths before returning metadata
        sanitized = json.loads(json.dumps(self._registry))
        for m in sanitized.get("models", {}).values():
            m.pop("artifact_relpath", None)
        sanitized.pop("calibration_artifact_relpath", None)
        sanitized["calibration"] = self.uncertainty_service.get_calibration_summary()
        return sanitized

    def predict_wf6_sequential(
        self,
        raw_water: RawWaterInputs,
        dosage_history_through_t_minus_1: list[float],
        turbidity_t_minus_1: float,
        inflow_t_minus_1: float,
        confidence_level: float = 0.90,
        routing_reason: str = "Explicit sequential one-step-ahead (H=1) tracking request with full current-day raw-water and 30-day operational history.",
    ) -> ForecastOutput:
        model = self._load_wf6()
        X_df = prepare_wf6_features(
            raw_water=raw_water,
            dosage_history_through_t_minus_1=dosage_history_through_t_minus_1,
            turbidity_t_minus_1=turbidity_t_minus_1,
            inflow_t_minus_1=inflow_t_minus_1,
        )
        assert list(X_df.columns) == WF6_FEATURE_ORDER
        pred_val = round(float(model.predict(X_df)[0]), 4)
        interval = self.uncertainty_service.compute_interval(
            point_prediction=pred_val,
            method_key="wf6_sequential_rf",
            horizon_days=1,
            confidence_level=confidence_level,
        )
        limitations = [
            "Valid strictly for H=1 sequential operational tracking when current-day raw-water logs and t-1 dosage are available.",
            "Holdout Test (2024-12-19 to 2025-08-31, n=256): MAE = 2.142, RMSE = 2.987, R² = 0.6916 (dataset units).",
            "Does not establish multi-day open-loop forecasting capability.",
        ]
        return ForecastOutput(
            method_key="wf6_sequential_rf",
            method_label="WF-6 Random Forest (11-Feature Sequential H=1 Tracking)",
            is_trained_ml_model=True,
            model_id="ds001_wf6_rf_v1",
            model_version="1.0.0",
            experiment_id="DS001-EXP002",
            horizon_days=1,
            point_prediction=pred_val,
            target_unit="dataset_units_unverified",
            interval=interval,
            routing_reason=routing_reason,
            input_availability={
                "same_day_raw_water_available": True,
                "previous_day_raw_water_lags_available": True,
                "dosage_history_days": len(dosage_history_through_t_minus_1),
                "future_measurements_used": False,
            },
            feature_values_used={k: round(float(X_df.iloc[0][k]), 4) for k in WF6_FEATURE_ORDER},
            warnings=list(BASE_WARNINGS),
            limitations=limitations,
            generated_at=datetime.now(timezone.utc).isoformat(),
        )

    def predict_recursive_horizons(
        self,
        dosage_history_through_origin: list[float],
        horizons: list[int] | None = None,
        confidence_level: float = 0.90,
        routing_reason: str = "Multi-step / future forecast without future raw-water or intermediate dosage observations (EXP003 Recursive RF).",
    ) -> list[ForecastOutput]:
        requested_horizons = horizons if horizons is not None else [1, 3, 7]
        for h in requested_horizons:
            if h not in (1, 3, 7):
                raise ValueError(f"Unsupported horizon_days={h} for EXP003 Recursive RF. Supported: [1, 3, 7].")

        model = self._load_recursive_rf()
        hist = _validate_dosage_history(dosage_history_through_origin, min_length=30)
        initial_features_df = prepare_origin_dosage_lag_features(hist)

        # Roll forward recursively up to max requested horizon using ONLY predicted values for intermediate steps
        max_h = max(requested_horizons)
        rolling_buf = list(hist[-30:])
        step_predictions: dict[int, float] = {}
        for step in range(1, max_h + 1):
            lag0 = float(rolling_buf[-1])
            lag1 = float(rolling_buf[-2])
            diff1 = lag0 - lag1
            roll7 = float(np.mean(rolling_buf[-7:]))
            roll30 = float(np.mean(rolling_buf[-30:]))
            x_step = pd.DataFrame([[lag0, lag1, diff1, roll7, roll30]], columns=RECURSIVE_RF_FEATURE_ORDER)
            assert list(x_step.columns) == RECURSIVE_RF_FEATURE_ORDER
            y_hat = round(float(model.predict(x_step)[0]), 4)
            step_predictions[step] = y_hat
            rolling_buf.append(y_hat)

        horizon_perf_notes = {
            1: "Holdout Test H=1d: MAE = 2.661, RMSE = 3.716, R² = 0.5228 (without same-day raw water).",
            3: "Holdout Test H=3d: MAE = 3.459, RMSE = 4.574, R² = 0.2782 — forecast accuracy degrades substantially by day 3.",
            7: "Holdout Test H=7d: MAE = 3.944, RMSE = 5.266, R² = 0.0199 — near mean-level variance explanation; wide uncertainty band.",
        }

        outputs: list[ForecastOutput] = []
        now_iso = datetime.now(timezone.utc).isoformat()
        for h in requested_horizons:
            pred_val = step_predictions[h]
            interval = self.uncertainty_service.compute_interval(
                point_prediction=pred_val,
                method_key="exp003_recursive_rf",
                horizon_days=h,
                confidence_level=confidence_level,
            )
            step_warnings = list(BASE_WARNINGS)
            if h >= 3:
                step_warnings.append(
                    f"Forecast horizon degradation warning (H={h}d): without future raw-water measurements, "
                    "recursive error accumulates and R² drops sharply."
                )
            outputs.append(
                ForecastOutput(
                    method_key="exp003_recursive_rf",
                    method_label=f"EXP003 Recursive Random Forest (H={h}d Open-Loop Forecast)",
                    is_trained_ml_model=True,
                    model_id="ds001_exp003_recursive_rf_v1",
                    model_version="1.0.0",
                    experiment_id="DS001-EXP003",
                    horizon_days=h,
                    point_prediction=pred_val,
                    target_unit="dataset_units_unverified",
                    interval=interval,
                    routing_reason=routing_reason,
                    input_availability={
                        "same_day_raw_water_available": False,
                        "future_raw_water_available": False,
                        "intermediate_actual_dosages_used": False,
                        "dosage_history_days": len(hist),
                    },
                    feature_values_used={k: round(float(initial_features_df.iloc[0][k]), 4) for k in RECURSIVE_RF_FEATURE_ORDER},
                    warnings=step_warnings,
                    limitations=[
                        horizon_perf_notes[h],
                        "Relies on continuity of historical operator dosing decisions; lags behind abrupt step changes.",
                    ],
                    generated_at=now_iso,
                )
            )
        return outputs

    def predict_persistence_baseline(
        self,
        last_known_dosage: float,
        horizons: list[int] | None = None,
        confidence_level: float = 0.90,
        routing_reason: str = "Explicit Persistence Baseline reference request (non-ML carry-forward benchmark).",
    ) -> list[ForecastOutput]:
        requested_horizons = horizons if horizons is not None else [1, 3, 7]
        for h in requested_horizons:
            if h not in (1, 3, 7):
                raise ValueError(f"Unsupported horizon_days={h} for Persistence Baseline. Supported: [1, 3, 7].")

        y0 = round(_validate_finite_positive("last_known_dosage", last_known_dosage, allow_zero=False), 4)
        baseline_perf = {
            1: "Holdout Test Persistence H=1d: MAE = 2.566, RMSE = 3.628, R² = 0.5451.",
            3: "Holdout Test Persistence H=3d: MAE = 3.275, RMSE = 4.460, R² = 0.3125.",
            7: "Holdout Test Persistence H=7d: MAE = 4.184, RMSE = 5.358, R² = 0.0080.",
        }

        outputs: list[ForecastOutput] = []
        now_iso = datetime.now(timezone.utc).isoformat()
        for h in requested_horizons:
            interval = self.uncertainty_service.compute_interval(
                point_prediction=y0,
                method_key="persistence_baseline",
                horizon_days=h,
                confidence_level=confidence_level,
            )
            outputs.append(
                ForecastOutput(
                    method_key="persistence_baseline",
                    method_label=f"Persistence Baseline y(t+{h}) = y(t) (Non-ML Reference)",
                    is_trained_ml_model=False,
                    model_id="ds001_persistence_baseline_v1",
                    model_version="1.0.0",
                    experiment_id="DS001-EXP003",
                    horizon_days=h,
                    point_prediction=y0,
                    target_unit="dataset_units_unverified",
                    interval=interval,
                    routing_reason=routing_reason,
                    input_availability={
                        "same_day_raw_water_available": False,
                        "future_raw_water_available": False,
                        "last_known_dosage_only": True,
                    },
                    feature_values_used={"last_known_dosage": y0},
                    warnings=[
                        "Reference baseline only — NOT a trained ML model.",
                        *BASE_WARNINGS,
                    ],
                    limitations=[
                        baseline_perf[h],
                        "Carries forward the last known dosage unchanged; cannot respond to raw-water changes.",
                    ],
                    generated_at=now_iso,
                )
            )
        return outputs

    def route_forecast(
        self,
        horizon_days: int,
        dosage_history: list[float],
        raw_water: RawWaterInputs | None = None,
        turbidity_t_minus_1: float | None = None,
        inflow_t_minus_1: float | None = None,
        confidence_level: float = 0.90,
        prefer_persistence_reference: bool = False,
    ) -> ForecastOutput:
        """Explicit, transparent routing policy — never silently switches methods."""
        if horizon_days not in (1, 3, 7):
            raise ValueError(f"Unsupported horizon_days={horizon_days}. Supported horizons: [1, 3, 7].")

        if prefer_persistence_reference:
            hist = _validate_dosage_history(dosage_history, min_length=1)
            return self.predict_persistence_baseline(
                last_known_dosage=hist[-1],
                horizons=[horizon_days],
                confidence_level=confidence_level,
                routing_reason=f"Selected Persistence Baseline for H={horizon_days}d because user explicitly requested non-ML reference mode.",
            )[0]

        has_full_wf6_inputs = (
            raw_water is not None
            and turbidity_t_minus_1 is not None
            and inflow_t_minus_1 is not None
        )

        if horizon_days == 1 and has_full_wf6_inputs:
            return self.predict_wf6_sequential(
                raw_water=raw_water,
                dosage_history_through_t_minus_1=dosage_history,
                turbidity_t_minus_1=turbidity_t_minus_1,
                inflow_t_minus_1=inflow_t_minus_1,
                confidence_level=confidence_level,
                routing_reason=(
                    "Selected WF-6 Sequential Random Forest (H=1) because all current-day raw-water inputs, "
                    "t-1 turbidity/inflow lags, and 30-day dosage history were provided."
                ),
            )

        if horizon_days == 1 and not has_full_wf6_inputs:
            return self.predict_recursive_horizons(
                dosage_history_through_origin=dosage_history,
                horizons=[1],
                confidence_level=confidence_level,
                routing_reason=(
                    "Selected EXP003 Recursive Random Forest (H=1) because current-day raw-water or t-1 raw-water lags "
                    "were not provided; routed explicitly to lag-only dosage trajectory."
                ),
            )[0]

        # Multi-day horizons (H=3 or H=7) always route to EXP003 Recursive RF without future raw-water leakage
        return self.predict_recursive_horizons(
            dosage_history_through_origin=dosage_history,
            horizons=[horizon_days],
            confidence_level=confidence_level,
            routing_reason=(
                f"Selected EXP003 Recursive Random Forest for H={horizon_days}d because multi-day future raw-water "
                "measurements are unavailable; rolled forward recursively using predicted dosages only."
            ),
        )[0]
