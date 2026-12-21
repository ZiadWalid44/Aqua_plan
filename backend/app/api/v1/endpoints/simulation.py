"""Stage 4 & 6 /api/v1/simulation/* endpoints for multi-chemical simulation, OPEX & constrained optimization."""

from __future__ import annotations

from typing import Any
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from backend.app.services.process_simulation import (
    ChemicalPriceSpec,
    PlantHydraulicsSpec,
    SimulationScenarioInput,
    compare_treatment_alternatives,
    optimize_treatment_operation,
)

router = APIRouter(prefix="/simulation", tags=["stage4-process-simulation"])


class ScenarioPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    scenario_id: str = Field(..., min_length=1, max_length=64)
    label: str = Field(..., min_length=1, max_length=120)
    inflow_m3_day: float = Field(..., gt=0)
    raw_turbidity_ntu: float = Field(..., gt=0)
    temperature_c: float = Field(..., gt=0, le=50)
    ph: float = Field(..., ge=4.0, le=11.0)
    coagulant_dose_mg_l: float = Field(..., ge=0, le=300)
    polymer_dose_mg_l: float | None = Field(default=None, ge=0, le=5.0)
    chlorine_dose_mg_l: float | None = Field(default=None, ge=0, le=15.0)


class CompareAlternativesRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    scenarios: list[ScenarioPayload] = Field(..., min_length=1, max_length=6)


class OptimizeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    inflow_m3_day: float = Field(..., gt=0)
    raw_turbidity_ntu: float = Field(..., gt=0)
    temperature_c: float = Field(..., gt=0, le=50)
    ph: float = Field(..., ge=4.0, le=11.0)
    target_filtered_turbidity_ntu: float = Field(default=0.85, gt=0.1, le=1.0)


@router.post("/compare")
def compare_alternatives_endpoint(req: CompareAlternativesRequest) -> dict[str, Any]:
    try:
        items = [
            SimulationScenarioInput(
                scenario_id=s.scenario_id,
                label=s.label,
                inflow_m3_day=s.inflow_m3_day,
                raw_turbidity_ntu=s.raw_turbidity_ntu,
                temperature_c=s.temperature_c,
                ph=s.ph,
                coagulant_dose_mg_l=s.coagulant_dose_mg_l,
                polymer_dose_mg_l=s.polymer_dose_mg_l,
                chlorine_dose_mg_l=s.chlorine_dose_mg_l,
            )
            for s in req.scenarios
        ]
        return compare_treatment_alternatives(items, hydraulics=PlantHydraulicsSpec(), prices=ChemicalPriceSpec())
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/optimize")
def optimize_operation_endpoint(req: OptimizeRequest) -> dict[str, Any]:
    try:
        return optimize_treatment_operation(
            inflow_m3_day=req.inflow_m3_day,
            raw_turbidity_ntu=req.raw_turbidity_ntu,
            temperature_c=req.temperature_c,
            ph=req.ph,
            target_filtered_turbidity_ntu=req.target_filtered_turbidity_ntu,
            hydraulics=PlantHydraulicsSpec(),
            prices=ChemicalPriceSpec(),
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
