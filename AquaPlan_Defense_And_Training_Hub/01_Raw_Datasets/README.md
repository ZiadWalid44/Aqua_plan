# Multi-Station Drinking Water Treatment Operational and Water-Quality Dataset with Chemical-Dosing Reference Tables, Baghdad, Iraq (2022-2026)

## Overview

This dataset contains daily operational and water-quality records from four full-scale drinking water treatment plants in Baghdad, Iraq: Kadhimiya, Karama, Resafa, and Tarmyya (Al-Karkh). The records cover 1 January 2022 through 1 January 2026 and support research on multi-station, multi-horizon alum and chlorine dose forecasting.

The four station files contain 4,810 observations in total. Supporting files provide jar-test alum dosing data, operational alum and polymer dosing rules, chlorine-dose target rules, station capacities and daily chemical consumption, dosing-pump settings, and drinking-water reference limits.

## Station files

| File | Station | Records | Period |
|---|---|---:|---|
| `kadhimiya_operational_water_quality_2022_2026.xlsx` | Kadhimiya | 1,224 | 2022-01-01 to 2026-01-01 |
| `karama_operational_water_quality_2022_2026.xlsx` | Karama | 1,130 | 2022-01-01 to 2026-01-01 |
| `resafa_operational_water_quality_2022_2026.xlsx` | Resafa | 1,250 | 2022-01-01 to 2026-01-01 |
| `tarmyya_operational_water_quality_2022_2026.xlsx` | Tarmyya (Al-Karkh) | 1,206 | 2022-01-01 to 2026-01-01 |

The station datasets contain one observation per row and 17 columns. Dates are unique within each station file. The sequence is not necessarily continuous because some calendar dates were not recorded.

## Variables

The variables are date; raw- and final-water temperature; turbidity; aluminum; total dissolved solids; pH; chlorine; alkalinity; and conductivity. Definitions, units, ranges, and completeness information are provided in `data_dictionary.xlsx`.

`Al_raw` and `Chlorine_raw` are recorded as zero because the incoming river water had not received added alum or chlorine. These zeros are valid recorded values and are not missing-value placeholders.

## Supporting reference files

- `jar_test_alum_dosing_data.xlsx`: paired turbidity and alum-dose values used to construct alum-dose targets.
- `alum_and_polymer_dosing_reference.xlsx`: operational alum and polymer dosing rules used by the study code and analyses.
- `chlorine_dose_target_rules.xlsx`: chlorine-dose target rules indexed by temperature, turbidity, and pH bands.
- `station_capacity_and_chemical_consumption.xlsx`: plant production capacity and daily alum and chlorine consumption reference values.
- `dosing_pump_settings.xlsx`: small- and large-pump stroke settings at two concentration levels.
- `drinking_water_reference_limits.xlsx`: reference limits used in the study. Users should consult the authoritative WHO and US EPA publications before applying these values in regulatory or clinical decisions.

## Data provenance and study use

The primary operational and water-quality records were obtained from the Baghdad Mayoralty (Amanat Baghdad), with permission for research dissemination. The data were used in the manuscript titled "Relation-Guided Adaptive Federated Residual Learning for Multi-Horizon Chemical Dose Forecasting across Drinking Water Treatment Plants."

In the associated study, chemical-dose targets were constructed from operational rule tables. Alum targets were derived from raw-water turbidity and the jar-test data. Chlorine targets were derived from temperature, final-water turbidity, and final-water pH. The published files retain the underlying operational records and reference tables rather than embedding model predictions.

## Recommended citation

Al-Chalabi, Sadeem Marouf M.; Aliesawi, Salah A.; Abd, Dhafar Hamed. *Multi-Station Drinking Water Treatment Operational and Water-Quality Dataset with Chemical-Dosing Reference Tables, Baghdad, Iraq (2022-2026).* Zenodo. DOI to be assigned.

## License

The intended license is Creative Commons Attribution 4.0 International (CC BY 4.0), subject to confirmation in the Zenodo record before publication.

## Contact

Corresponding author: Sadeem Marouf M. Al-Chalabi  
Email: sad24c1011@uoanbar.edu.iq  
ORCID: https://orcid.org/0000-0002-7390-8699

