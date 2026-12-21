# Stage 3 Measurement Validation & Unit Semantics Specification

## 1. Unit Conversion Classifications (`parameter_registry.py`)
- **`EXACT`:** Identity units (`NTU`, `pH_units`, `C`, `mg/L`, `uS/cm`), Kelvin (`T_C = T_K - 273.15`), Fahrenheit (`T_C = (T_F - 32) * 5/9`), SI metric scaling (`g/L -> mg/L`, `mS/cm -> uS/cm`, `ug/L -> mg/L`), and molecular ammonia to elemental nitrogen (`mg/L_as_NH3 -> mg/L_as_N` via `14.007 / 17.031`).
- **`CONDITIONAL`:**
  - `FNU -> NTU`: Numerical 1:1 equivalence is permitted when explicitly documented as ISO 7027 90-degree nephelometry (860 nm), while preserving a method-comparability note relative to US EPA 180.1 white-light nephelometry. Undocumented `FNU` receives a `WARNING` for unverified optical method comparability.
  - `ppm -> mg/L`: Dilute aqueous density assumption ($\rho \approx 1.000\text{ kg/L}$).
  - Bare `mg/L` on `ammonia_nitrogen` (`as N`) or `alkalinity` (`as CaCO3`).
- **`UNSUPPORTED` (Prohibited):**
  - `FAU` (Formazin Attenuation Units, transmitted-light attenuation) is prohibited from interchange with `NTU`/`FNU`.
  - `TDS <-> Conductivity` without site-calibrated empirical factor; `Turbidity <-> mg/L`; `alkalinity` in `meq/L`; `chlorine_dose` or `combined_chlorine` substituted for `chlorine_residual`.