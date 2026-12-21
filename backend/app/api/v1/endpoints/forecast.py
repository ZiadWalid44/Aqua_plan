"""Versioned /api/v1/forecast/* endpoints for Stage 5 DS-001 Forecasting & Uncertainty."""

from __future__ import annotations

from datetime import datetime, timezone
import json
from typing import Any
import uuid

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from backend.app.core.config import Settings, get_settings
from backend.app.database.base import get_db
from backend.app.database.stage5_models import ForecastAuditRecord
from backend.app.schemas.forecast import (
    CalibrationMetadataResponse,
    MultiHorizonForecastResponse,
    PersistenceForecastRequest,
    PredictionIntervalResponse,
    RecursiveForecastRequest,
    RoutedForecastRequest,
    SequentialForecastRequest,
    SingleForecastResponse,
)
from intelligence.prediction_models.ds001_forecaster import (
    DS001ForecastingEngine,
    ForecastOutput,
    ModelArtifactError,
    RawWaterInputs,
)
from intelligence.uncertainty.conformal_intervals import CalibrationArtifactError

router = APIRouter(prefix="/forecast", tags=["stage5-forecasting"])


def get_forecasting_engine(request: Request) -> DS001ForecastingEngine:
    settings: Settings = getattr(request.app.state, "settings", get_settings())
    engine: DS001ForecastingEngine | None = getattr(request.app.state, "ds001_engine", None)
    if engine is None:
        engine = DS001ForecastingEngine(models_root=settings.models_root)
        request.app.state.ds001_engine = engine
    return engine


def _to_response_and_persist(db: Session, out: ForecastOutput) -> SingleForecastResponse:
    forecast_id = f"FCT-{uuid.uuid4().hex[:12].upper()}"
    resp = SingleForecastResponse(
        forecast_id=forecast_id,
        method=out.method_key,
        method_label=out.method_label,
        is_trained_ml_model=out.is_trained_ml_model,
        model_id=out.model_id,
        model_version=out.model_version,
        experiment_id=out.experiment_id,
        horizon_days=out.horizon_days,
        prediction=out.point_prediction,
        prediction_interval=PredictionIntervalResponse(
            lower_bound=out.interval.lower_bound,
            upper_bound=out.interval.upper_bound,
            half_width_q=out.interval.half_width_q,
            full_width_2q=out.interval.full_width_2q,
        ),
        confidence_level=out.interval.confidence_level,
        calibration_metadata=CalibrationMetadataResponse(
            calibration_id=out.interval.calibration_id,
            calibration_policy=out.interval.calibration_policy,
            calibration_window=out.interval.calibration_window,
            calibration_sample_size=out.interval.calibration_sample_size,
            adaptive_conformal_enabled=out.interval.adaptive_conformal_enabled,
            disclaimers=out.interval.disclaimers,
        ),
        routing_reason=out.routing_reason,
        input_availability=out.input_availability,
        warnings=out.warnings,
        limitations=out.limitations,
        generated_at=out.generated_at,
    )

    rec = ForecastAuditRecord(
        forecast_id=forecast_id,
        method_key=out.method_key,
        model_id=out.model_id,
        model_version=out.model_version,
        horizon_days=out.horizon_days,
        prediction_value=out.point_prediction,
        lower_bound=out.interval.lower_bound,
        upper_bound=out.interval.upper_bound,
        confidence_level=out.interval.confidence_level,
        calibration_id=out.interval.calibration_id,
        payload_json=resp.model_dump_json(),
    )
    db.add(rec)
    db.commit()
    return resp


@router.get("/metadata")
def get_forecast_metadata(engine: DS001ForecastingEngine = Depends(get_forecasting_engine)) -> dict[str, Any]:
    try:
        return engine.get_registry_metadata()
    except (ModelArtifactError, CalibrationArtifactError) as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.post("/sequential", response_model=SingleForecastResponse)
def forecast_sequential_wf6(
    req: SequentialForecastRequest,
    db: Session = Depends(get_db),
    engine: DS001ForecastingEngine = Depends(get_forecasting_engine),
) -> SingleForecastResponse:
    try:
        raw = RawWaterInputs(
            water_temperature=req.raw_water.water_temperature,
            inflow=req.raw_water.inflow,
            turbidity=req.raw_water.turbidity,
            ph=req.raw_water.ph,
            ammonia_nitrogen=req.raw_water.ammonia_nitrogen,
            pre_ozonation=req.raw_water.pre_ozonation,
        )
        out = engine.predict_wf6_sequential(
            raw_water=raw,
            dosage_history_through_t_minus_1=req.dosage_history,
            turbidity_t_minus_1=req.turbidity_lag1,
            inflow_t_minus_1=req.inflow_lag1,
            confidence_level=req.confidence_level,
        )
        return _to_response_and_persist(db, out)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except (ModelArtifactError, CalibrationArtifactError) as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.post("/recursive", response_model=MultiHorizonForecastResponse)
def forecast_recursive_exp003(
    req: RecursiveForecastRequest,
    db: Session = Depends(get_db),
    engine: DS001ForecastingEngine = Depends(get_forecasting_engine),
) -> MultiHorizonForecastResponse:
    try:
        # Preserve deterministic ordering without duplicates
        unique_horizons = list(dict.fromkeys(req.horizons))
        outs = engine.predict_recursive_horizons(
            dosage_history_through_origin=req.dosage_history,
            horizons=unique_horizons,
            confidence_level=req.confidence_level,
        )
        responses = [_to_response_and_persist(db, o) for o in outs]
        return MultiHorizonForecastResponse(
            batch_id=f"BCH-{uuid.uuid4().hex[:10].upper()}",
            method="exp003_recursive_rf",
            is_trained_ml_model=True,
            model_id="ds001_exp003_recursive_rf_v1",
            model_version="1.0.0",
            confidence_level=req.confidence_level,
            forecasts=responses,
            generated_at=datetime.now(timezone.utc).isoformat(),
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except (ModelArtifactError, CalibrationArtifactError) as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.post("/persistence", response_model=MultiHorizonForecastResponse)
def forecast_persistence_baseline(
    req: PersistenceForecastRequest,
    db: Session = Depends(get_db),
    engine: DS001ForecastingEngine = Depends(get_forecasting_engine),
) -> MultiHorizonForecastResponse:
    try:
        unique_horizons = list(dict.fromkeys(req.horizons))
        outs = engine.predict_persistence_baseline(
            last_known_dosage=req.last_known_dosage,
            horizons=unique_horizons,
            confidence_level=req.confidence_level,
        )
        responses = [_to_response_and_persist(db, o) for o in outs]
        return MultiHorizonForecastResponse(
            batch_id=f"BCH-{uuid.uuid4().hex[:10].upper()}",
            method="persistence_baseline",
            is_trained_ml_model=False,
            model_id="ds001_persistence_baseline_v1",
            model_version="1.0.0",
            confidence_level=req.confidence_level,
            forecasts=responses,
            generated_at=datetime.now(timezone.utc).isoformat(),
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except (ModelArtifactError, CalibrationArtifactError) as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.post("/route", response_model=SingleForecastResponse)
def forecast_routed(
    req: RoutedForecastRequest,
    db: Session = Depends(get_db),
    engine: DS001ForecastingEngine = Depends(get_forecasting_engine),
) -> SingleForecastResponse:
    try:
        raw = None
        if req.raw_water is not None:
            raw = RawWaterInputs(
                water_temperature=req.raw_water.water_temperature,
                inflow=req.raw_water.inflow,
                turbidity=req.raw_water.turbidity,
                ph=req.raw_water.ph,
                ammonia_nitrogen=req.raw_water.ammonia_nitrogen,
                pre_ozonation=req.raw_water.pre_ozonation,
            )
        out = engine.route_forecast(
            horizon_days=req.horizon_days,
            dosage_history=req.dosage_history,
            raw_water=raw,
            turbidity_t_minus_1=req.turbidity_lag1,
            inflow_t_minus_1=req.inflow_lag1,
            confidence_level=req.confidence_level,
            prefer_persistence_reference=req.prefer_persistence_reference,
        )
        return _to_response_and_persist(db, out)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except (ModelArtifactError, CalibrationArtifactError) as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.get("/history")
def list_recent_forecasts(limit: int = 10, db: Session = Depends(get_db)) -> dict[str, Any]:
    safe_limit = min(max(int(limit), 1), 50)
    rows = (
        db.query(ForecastAuditRecord)
        .order_by(ForecastAuditRecord.id.desc())
        .limit(safe_limit)
        .all()
    )
    return {
        "count": len(rows),
        "items": [json.loads(r.payload_json) for r in rows],
    }
