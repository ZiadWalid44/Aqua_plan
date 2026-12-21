"""Stage 4 & 6: Deterministic Multi-Chemical Water Treatment Simulation, OPEX Cost Engine & Constrained Optimizer.

Models hydraulic retention, velocity gradients (G), surface overflow rate (SOR),
clarifier/filter turbidity removal, multi-chemical dosing (Coagulant, Polymer, pH Adjuster,
Pre/Post Chlorination), EGP operational cost breakdown, and constrained optimization
against Egyptian Decree 182/2025 potable benchmarks.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import math
from typing import Any


@dataclass(frozen=True)
class PlantHydraulicsSpec:
    """Standard full-scale conventional surface-water treatment plant geometry."""

    rapid_mix_volume_m3: float = 45.0
    flocculation_volume_m3: float = 1800.0
    sedimentation_area_m2: float = 1450.0
    sedimentation_depth_m: float = 4.2
    filtration_area_m2: float = 360.0
    filtration_nominal_efficiency: float = 0.91


@dataclass(frozen=True)
class ChemicalPriceSpec:
    """Local Egyptian market reference unit prices (EGP per kg)."""

    coagulant_egp_kg: float = 14.5     # Aluminum Sulfate (Alum)
    polymer_egp_kg: float = 115.0      # Polyelectrolyte flocculant aid
    ph_adjuster_egp_kg: float = 18.0   # Lime / Caustic / Acid
    chlorine_egp_kg: float = 32.0      # Liquid Chlorine / Hypochlorite equivalent
    sludge_disposal_egp_ton: float = 350.0
    power_egp_m3: float = 0.28         # Pumping & mixing specific energy cost


@dataclass(frozen=True)
class SimulationScenarioInput:
    scenario_id: str
    label: str
    inflow_m3_day: float
    raw_turbidity_ntu: float
    temperature_c: float
    ph: float
    coagulant_dose_mg_l: float
    polymer_dose_mg_l: float | None = None
    chlorine_dose_mg_l: float | None = None
    rapid_mix_g_s_inv: float = 650.0
    flocculation_g_s_inv: float = 45.0
    filter_efficiency_override: float | None = None


def _water_dynamic_viscosity_pa_s(temp_c: float) -> float:
    """Empirical water dynamic viscosity (Pa.s) across 4°C - 40°C."""
    t = max(2.0, min(45.0, float(temp_c)))
    return 2.414e-5 * (10.0 ** (247.8 / (t + 133.15)))


def _compute_ph_adjustment(ph: float) -> tuple[str, float, float]:
    """Return (chemical_name, dose_mg_l, adjusted_ph) to keep water inside 6.8 - 8.2 window."""
    if ph < 6.8:
        delta = 7.2 - ph
        return ("Hydrated Lime (Ca(OH)2)", round(delta * 14.0, 2), round(min(7.3, ph + delta * 0.9), 2))
    if ph > 8.2:
        delta = ph - 7.7
        return ("Sulfuric Acid / CO2", round(delta * 11.0, 2), round(max(7.6, ph - delta * 0.9), 2))
    return ("None Required", 0.0, round(ph, 2))


def simulate_treatment_scenario(
    scenario: SimulationScenarioInput,
    hydraulics: PlantHydraulicsSpec | None = None,
    prices: ChemicalPriceSpec | None = None,
) -> dict[str, Any]:
    """Run deterministic physical-chemical & OPEX simulation for a single operational alternative."""
    plant = hydraulics or PlantHydraulicsSpec()
    price = prices or ChemicalPriceSpec()

    q_day = float(scenario.inflow_m3_day)
    if q_day <= 0:
        raise ValueError("inflow_m3_day must be > 0.")
    turb_raw = max(0.1, float(scenario.raw_turbidity_ntu))
    temp_c = float(scenario.temperature_c)
    ph = float(scenario.ph)
    dose = max(0.0, float(scenario.coagulant_dose_mg_l))

    # Multi-chemical dosing determination
    polymer_dose = (
        max(0.0, float(scenario.polymer_dose_mg_l))
        if scenario.polymer_dose_mg_l is not None
        else (round(min(0.6, 0.1 + 0.004 * turb_raw), 2) if turb_raw >= 30.0 else 0.0)
    )
    ph_chem_name, ph_dose_mg_l, treated_ph = _compute_ph_adjustment(ph)

    # Pre + Post Chlorination for Decree 182/2025 free residual target (0.2 - 0.5 mg/L)
    if scenario.chlorine_dose_mg_l is not None:
        total_chlorine_mg_l = max(0.0, float(scenario.chlorine_dose_mg_l))
    else:
        total_chlorine_mg_l = round(1.8 + 0.025 * turb_raw + max(0.0, (temp_c - 20.0) * 0.04), 2)
    pre_chlorine_mg_l = round(total_chlorine_mg_l * 0.65, 2)
    post_chlorine_mg_l = round(total_chlorine_mg_l - pre_chlorine_mg_l, 2)
    chlorine_demand = 1.45 + 0.024 * turb_raw + max(0.0, (temp_c - 20.0) * 0.038)
    free_residual_chlorine_mg_l = round(max(0.0, total_chlorine_mg_l - chlorine_demand), 2)

    q_hour = q_day / 24.0
    q_sec = q_day / 86400.0

    # 1. Hydraulic Retention Times (HRT) & Surface Overflow Rate (SOR)
    rapid_mix_hrt_sec = plant.rapid_mix_volume_m3 / q_sec
    flocculation_hrt_min = (plant.flocculation_volume_m3 / q_hour) * 60.0
    sedimentation_vol_m3 = plant.sedimentation_area_m2 * plant.sedimentation_depth_m
    sedimentation_hrt_hr = sedimentation_vol_m3 / q_hour
    sor_m_day = q_day / plant.sedimentation_area_m2
    filtration_rate_m_hr = q_hour / plant.filtration_area_m2

    # 2. Temperature, pH & Polymer Kinetic Modifiers
    ph_penalty = math.exp(-0.45 * ((treated_ph - 7.3) ** 2))
    temp_factor = min(1.06, max(0.82, 0.94 + 0.006 * (temp_c - 15.0)))
    hydraulic_factor = 1.0 if sor_m_day <= 36.0 else max(0.70, 36.0 / sor_m_day)
    polymer_boost = 1.0 + min(0.05, polymer_dose * 0.09)

    # 3. Coagulation + Flocculation + Sedimentation Removal Efficiency
    half_sat_dose = 6.5 + 0.14 * turb_raw
    dose_response = dose / (dose + half_sat_dose) if dose > 0 else 0.0
    base_clarifier_eff = 0.30 + 0.66 * dose_response
    clarifier_eff = min(
        0.96,
        max(0.15, base_clarifier_eff * ph_penalty * temp_factor * hydraulic_factor * polymer_boost),
    )

    settled_turbidity_ntu = round(turb_raw * (1.0 - clarifier_eff), 3)

    # 4. Rapid Sand Filtration Polishing
    filter_eff = (
        float(scenario.filter_efficiency_override)
        if scenario.filter_efficiency_override is not None
        else plant.filtration_nominal_efficiency
    )
    if filtration_rate_m_hr > 10.0:
        filter_eff *= max(0.75, 10.0 / filtration_rate_m_hr)
    filter_eff = min(0.96, max(0.50, filter_eff))

    filtered_turbidity_ntu = round(settled_turbidity_ntu * (1.0 - filter_eff), 3)
    overall_turbidity_removal_pct = round((1.0 - (filtered_turbidity_ntu / turb_raw)) * 100.0, 2)

    # 5. Multi-Chemical Mass Balance & EGP OPEX Cost Breakdown
    coag_kg_day = round((q_day * dose) / 1000.0, 2)
    poly_kg_day = round((q_day * polymer_dose) / 1000.0, 2)
    ph_kg_day = round((q_day * ph_dose_mg_l) / 1000.0, 2)
    cl_kg_day = round((q_day * total_chlorine_mg_l) / 1000.0, 2)
    total_chem_kg_day = round(coag_kg_day + poly_kg_day + ph_kg_day + cl_kg_day, 2)

    removed_tss_mg_l = max(0.0, (turb_raw - filtered_turbidity_ntu) * 1.15)
    sludge_dry_kg_day = round(((q_day * removed_tss_mg_l) / 1000.0) + 0.35 * coag_kg_day, 2)

    coag_cost_day = round(coag_kg_day * price.coagulant_egp_kg, 2)
    poly_cost_day = round(poly_kg_day * price.polymer_egp_kg, 2)
    ph_cost_day = round(ph_kg_day * price.ph_adjuster_egp_kg, 2)
    cl_cost_day = round(cl_kg_day * price.chlorine_egp_kg, 2)
    chem_cost_day = round(coag_cost_day + poly_cost_day + ph_cost_day + cl_cost_day, 2)
    sludge_cost_day = round((sludge_dry_kg_day / 1000.0) * price.sludge_disposal_egp_ton, 2)
    power_cost_day = round(q_day * price.power_egp_m3, 2)
    total_opex_day = round(chem_cost_day + sludge_cost_day + power_cost_day, 2)
    total_opex_month = round(total_opex_day * 30.0, 2)
    cost_per_m3_egp = round(total_opex_day / q_day, 4)

    # 6. Engineering & Egyptian Decree 182/2025 Checks
    decree_182_turbidity_limit_ntu = 1.0
    compliant_turbidity = filtered_turbidity_ntu <= decree_182_turbidity_limit_ntu
    compliant_ph = 6.5 <= treated_ph <= 8.5
    compliant_chlorine = 0.2 <= free_residual_chlorine_mg_l <= 0.5
    compliant_decree_182 = compliant_turbidity and compliant_ph

    engineering_flags: list[str] = []
    if sor_m_day > 36.0:
        engineering_flags.append(
            f"Surface Overflow Rate ({sor_m_day:.1f} m/d) exceeds conventional clarifier guideline (<= 36 m/d)."
        )
    if flocculation_hrt_min < 20.0:
        engineering_flags.append(
            f"Flocculation HRT ({flocculation_hrt_min:.1f} min) is below recommended 20–40 min window."
        )
    if filtration_rate_m_hr > 10.0:
        engineering_flags.append(
            f"Filtration loading ({filtration_rate_m_hr:.2f} m/h) exceeds rapid gravity filter range (5–10 m/h)."
        )
    if not compliant_turbidity:
        engineering_flags.append(
            f"Filtered turbidity ({filtered_turbidity_ntu:.3f} NTU) exceeds Egyptian Decree 182/2025 limit (1.0 NTU)."
        )
    if not compliant_chlorine:
        engineering_flags.append(
            f"Free residual chlorine ({free_residual_chlorine_mg_l:.2f} mg/L) outside 0.20–0.50 mg/L distribution target."
        )

    compliance_bonus = 45.0 if compliant_decree_182 else 0.0
    turbidity_score = max(0.0, 35.0 * (1.0 - min(1.0, filtered_turbidity_ntu / 1.5)))
    chemical_efficiency_score = max(0.0, 20.0 * (1.0 - min(1.0, dose / 120.0)))
    engineering_score = round(compliance_bonus + turbidity_score + chemical_efficiency_score, 1)

    return {
        "scenario_id": scenario.scenario_id,
        "label": scenario.label,
        "inputs": {
            "inflow_m3_day": round(q_day, 1),
            "raw_turbidity_ntu": round(turb_raw, 2),
            "temperature_c": round(temp_c, 1),
            "ph": round(ph, 2),
            "coagulant_dose_mg_l": round(dose, 2),
        },
        "hydraulics": {
            "rapid_mix_hrt_sec": round(rapid_mix_hrt_sec, 1),
            "flocculation_hrt_min": round(flocculation_hrt_min, 1),
            "sedimentation_hrt_hr": round(sedimentation_hrt_hr, 2),
            "surface_overflow_rate_m_day": round(sor_m_day, 2),
            "filtration_rate_m_hr": round(filtration_rate_m_hr, 2),
            "dynamic_viscosity_mpa_s": round(_water_dynamic_viscosity_pa_s(temp_c) * 1000.0, 3),
        },
        "chemical_dosing": {
            "coagulant": {"name": "Aluminum Sulfate (Alum)", "dose_mg_l": round(dose, 2), "kg_day": coag_kg_day, "cost_egp_day": coag_cost_day},
            "polymer": {"name": "Flocculant Polymer", "dose_mg_l": round(polymer_dose, 2), "kg_day": poly_kg_day, "cost_egp_day": poly_cost_day},
            "ph_adjuster": {"name": ph_chem_name, "dose_mg_l": ph_dose_mg_l, "kg_day": ph_kg_day, "cost_egp_day": ph_cost_day},
            "chlorination": {
                "name": "Pre + Post Chlorine",
                "pre_dose_mg_l": pre_chlorine_mg_l,
                "post_dose_mg_l": post_chlorine_mg_l,
                "total_dose_mg_l": total_chlorine_mg_l,
                "free_residual_mg_l": free_residual_chlorine_mg_l,
                "kg_day": cl_kg_day,
                "cost_egp_day": cl_cost_day,
            },
        },
        "cost_breakdown": {
            "currency": "EGP",
            "chemicals_egp_day": chem_cost_day,
            "sludge_egp_day": sludge_cost_day,
            "power_egp_day": power_cost_day,
            "total_opex_egp_day": total_opex_day,
            "total_opex_egp_month": total_opex_month,
            "cost_per_m3_egp": cost_per_m3_egp,
        },
        "process_outcomes": {
            "clarifier_removal_pct": round(clarifier_eff * 100.0, 2),
            "settled_turbidity_ntu": settled_turbidity_ntu,
            "filtered_turbidity_ntu": filtered_turbidity_ntu,
            "treated_ph": treated_ph,
            "free_residual_chlorine_mg_l": free_residual_chlorine_mg_l,
            "overall_turbidity_removal_pct": overall_turbidity_removal_pct,
            "chemical_consumption_kg_day": total_chem_kg_day,
            "sludge_dry_kg_day": sludge_dry_kg_day,
        },
        "evaluation": {
            "compliant_decree_182_2025": compliant_decree_182,
            "decree_turbidity_limit_ntu": decree_182_turbidity_limit_ntu,
            "engineering_score": engineering_score,
            "engineering_flags": engineering_flags,
        },
    }


def optimize_treatment_operation(
    inflow_m3_day: float,
    raw_turbidity_ntu: float,
    temperature_c: float,
    ph: float,
    target_filtered_turbidity_ntu: float = 0.85,
    hydraulics: PlantHydraulicsSpec | None = None,
    prices: ChemicalPriceSpec | None = None,
) -> dict[str, Any]:
    """Constrained OPEX optimizer: finds lowest EGP/m³ chemical recipe meeting Decree 182/2025."""
    best_feasible: dict[str, Any] | None = None
    best_fallback: dict[str, Any] | None = None

    for dose in range(4, 121, 2):
        for poly in (0.0, 0.15, 0.30, 0.50):
            res = simulate_treatment_scenario(
                SimulationScenarioInput(
                    scenario_id=f"opt_d{dose}_p{int(poly*100)}",
                    label=f"Optimized Recipe ({dose} mg/L Coagulant, {poly:.2f} mg/L Polymer)",
                    inflow_m3_day=inflow_m3_day,
                    raw_turbidity_ntu=raw_turbidity_ntu,
                    temperature_c=temperature_c,
                    ph=ph,
                    coagulant_dose_mg_l=float(dose),
                    polymer_dose_mg_l=poly,
                ),
                hydraulics=hydraulics,
                prices=prices,
            )
            turb = res["process_outcomes"]["filtered_turbidity_ntu"]
            cost = res["cost_breakdown"]["cost_per_m3_egp"]

            if res["evaluation"]["compliant_decree_182_2025"] and turb <= target_filtered_turbidity_ntu:
                if best_feasible is None or cost < best_feasible["cost_breakdown"]["cost_per_m3_egp"]:
                    best_feasible = res
            if best_fallback is None or turb < best_fallback["process_outcomes"]["filtered_turbidity_ntu"]:
                best_fallback = res

    chosen = best_feasible or best_fallback
    assert chosen is not None
    return {
        "feasible": best_feasible is not None,
        "target_filtered_turbidity_ntu": target_filtered_turbidity_ntu,
        "optimal_scenario": chosen,
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }


def compare_treatment_alternatives(
    scenarios: list[SimulationScenarioInput],
    hydraulics: PlantHydraulicsSpec | None = None,
    prices: ChemicalPriceSpec | None = None,
) -> dict[str, Any]:
    """Simulate and rank multiple operational alternatives for side-by-side decision support."""
    if not scenarios:
        raise ValueError("At least one scenario must be provided for comparison.")

    results = [simulate_treatment_scenario(s, hydraulics=hydraulics, prices=prices) for s in scenarios]
    best = max(results, key=lambda r: r["evaluation"]["engineering_score"])

    return {
        "compared_count": len(results),
        "recommended_scenario_id": best["scenario_id"],
        "recommended_label": best["label"],
        "alternatives": results,
        "engineering_disclaimer": (
            "Deterministic hydraulic, chemical dosing & OPEX model for operational decision support; "
            "verify coagulant adjustments with jar testing."
        ),
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }

