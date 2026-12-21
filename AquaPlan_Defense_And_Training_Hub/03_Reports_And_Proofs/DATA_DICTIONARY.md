# Unified Data Dictionary — AquaPlan Portfolio

## 1. Provenance & Coagulant Category Tags (Mandatory on Every Record)
- `provenance_class`: `full_scale_measured` | `pilot_measured` | `laboratory_measured` | `simulated` | `derived` | `reference_only`
- `filtration_technology`: `conventional_sand_filter` (`DS-001`, `DS-005`) | `ultrafiltration_membrane` (`DS-003`) | `jar_test_settling` (`DS-002`, `DS-004`)
- `coagulant_family`: `inorganic_metal_salt` (`DS-001`, `DS-002`, `DS-005`) | `natural_plant_biocoagulant` (`DS-004` *Moringa oleifera*) | `none_or_disinfectant_only` (`DS-003`)

## 2. Canonical Variable Extensions Added in Portfolio Sprint

| Canonical Variable | Domain / Stage | Canonical Unit | Supporting Datasets | Notes & Isolation Rules |
| :--- | :--- | :--- | :--- | :--- |
| `plant_or_station_id` | Facility Identity | `categorical` | `DS-001` (single), `DS-005` (4 Baghdad stations) | Required for plant-grouped validation splits |
| `sampling_point` | Process Location | `categorical` | `DS-001`, `DS-003`, `DS-005` | Never equate `clarified`, `sand_filtered`, and `ultrafiltration_permeate` |
| `jar_mixing_speed_rpm` | Jar-Test Kinetics | `rpm` | `DS-002`, `DS-004` | Rapid & slow mixing agitation rates |
| `jar_mixing_time_min` | Jar-Test Kinetics | `min` | `DS-002`, `DS-004` | Flocculation duration |
| `jar_settling_time_min` | Jar-Test Kinetics | `min` | `DS-002`, `DS-004` | Quiescent sedimentation duration |
| `polymer_dose_mg_l` | Coagulant Aid | `mg/L` | `DS-005` | Auxiliary flocculant polymer dosage |
| `chlorine_dose_mg_l` | Disinfection | `mg/L` | `DS-003`, `DS-005` | Verify measured vs. target rule in `DS-005` |
| `free_chlorine_mg_l` | Disinfection / Effluent | `mg/L` | `DS-003`, `DS-005` | Free residual chlorine |
| `orp_mv` | Disinfection Telemetry | `mV` | `DS-003` | Oxidation-reduction potential (5-min telemetry) |
| `dbp_thm_ug_l` | Disinfection By-Products | `ug/L` | `DS-002`, `DS-003` | Trihalomethanes formation |
| `microbiological_indicator` | Microbiological Quality | `CFU/100mL` or `MPN` | `DS-003` | Total coliforms / *E. coli* / HPC assays |
| `chemical_consumption_kg_d` | Operations & Costing | `kg/d` | `DS-005` (reference/logs), `DS-001` (derived from `Inflow * Dose`) | Distinguish measured plant stock usage from `Flow * Dose` calculation |