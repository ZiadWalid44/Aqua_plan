"""Pydantic v2 request and response schemas for Stage 5 DS-001 Forecasting & Uncertainty API."""

from __future__ import annotations

from typing import Any, Literal
from pydantic import BaseModel, ConfigDict, Field


class RawWaterSnapshotInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    water_temperature: float = Field(..., gt=0, description="Raw water temperature (dataset units)")
    inflow: float = Field(..., gt=0, description="Plant raw water inflow (dataset units)")
    turbidity: float = Field(..., ge=0, description="Raw water turbidity (dataset units)")
    ph: float = Field(..., ge=4.0, le=11.0, description="Raw water pH")
    ammonia_nitrogen: float = Field(..., ge=0, description="Raw water ammonia nitrogen (dataset units)")
    pre_ozonation: float = Field(..., ge=0, description="Pre-ozonation setpoint/measurement (dataset units)")


class SequentialForecastRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    raw_water: RawWaterSnapshotInput
    dosage_history: list[float] = Field(
        ...,
        min_length=30,
        description="At least 30 consecutive daily historical Coagulant Dosage values ordered oldest to most recent (through t-1).",
    )
    turbidity_lag1: float = Field(..., ge=0, description="Previous day (t-1) raw water turbidity")
    inflow_lag1: float = Field(..., gt=0, description="Previous day (t-1) raw water inflow")
    confidence_level: Literal[0.80, 0.90, 0.95] = 0.90


class RecursiveForecastRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    dosage_history: list[float] = Field(
        ...,
        min_length=30,
        description="At least 30 consecutive daily historical Coagulant Dosage values ordered oldest to most recent (through origin t).",
    )
    horizons: list[Literal[1, 3, 7]] = Field(default_factory=lambda: [1, 3, 7])
    confidence_level: Literal[0.80, 0.90, 0.95] = 0.90


class PersistenceForecastRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    last_known_dosage: float = Field(..., gt=0, description="Last observed actual Coagulant Dosage y(t)")
    horizons: list[Literal[1, 3, 7]] = Field(default_factory=lambda: [1, 3, 7])
    confidence_level: Literal[0.80, 0.90, 0.95] = 0.90


class RoutedForecastRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    horizon_days: Literal[1, 3, 7] = 1
    dosage_history: list[float] = Field(..., min_length=1)
    raw_water: RawWaterSnapshotInput | None = None
    turbidity_lag1: float | None = Field(default=None, ge=0)
    inflow_lag1: float | None = Field(default=None, gt=0)
    confidence_level: Literal[0.80, 0.90, 0.95] = 0.90
    prefer_persistence_reference: bool = False


class PredictionIntervalResponse(BaseModel):
    lower_bound: float
    upper_bound: float
    half_width_q: float
    full_width_2q: float
    is_safety_limit: Literal[False] = False
    interval_role: Literal["EMPIRICAL_HISTORICAL_DISPERSION_ONLY"] = "EMPIRICAL_HISTORICAL_DISPERSION_ONLY"


class CalibrationMetadataResponse(BaseModel):
    calibration_id: str
    calibration_policy: str
    calibration_window: dict[str, str]
    calibration_sample_size: int
    adaptive_conformal_enabled: bool
    disclaimers: list[str]


class SingleForecastResponse(BaseModel):
    forecast_id: str
    method: str
    method_label: str
    is_trained_ml_model: bool
    model_id: str
    model_version: str
    experiment_id: str
    horizon_days: int
    prediction: float
    target_unit: Literal["dataset_units_unverified"] = "dataset_units_unverified"
    is_optimal_or_safe_dose: Literal[False] = False
    prediction_interval: PredictionIntervalResponse
    confidence_level: float
    calibration_metadata: CalibrationMetadataResponse
    routing_reason: str
    input_availability: dict[str, Any]
    warnings: list[str]
    limitations: list[str]
    generated_at: str


class MultiHorizonForecastResponse(BaseModel):
    batch_id: str
    method: str
    is_trained_ml_model: bool
    model_id: str
    model_version: str
    confidence_level: float
    forecasts: list[SingleForecastResponse]
    generated_at: str
