# Data Gaps & Acquisition Plan — Post-Portfolio Sprint

## 1. Remaining Critical Data Gaps
1. **Energy Consumption (`kWh` / `kWh/m³`):** None of `DS-001` through `DS-005` provides measured electrical energy telemetry for raw-water intake pumps, rapid mixers, flocculators, or backwash pumps.
2. **Full-Scale Conventional Chlorination & CT Kinetics:** `DS-003` provides free chlorine and ORP on a decentralised ultrafiltration trial, while `DS-005`'s chlorination values must first pass provenance verification before use.
3. **Local Egyptian Full-Scale Operational Time-Series:** Still represented by published literature summaries (`Al-Ayat`, `El-Galaa`, `Rod El-Farag`) rather than multi-year raw CSV logs.

## 2. Immediate Next Steps
1. Execute `.\scripts\acquire_portfolio_sprint.ps1` and `.\.venv\Scripts\python.exe scripts\inspect_portfolio_sprint.py` locally to download `DS-004` and `DS-005` from Zenodo and log exact SHA-256 hashes.
2. Complete manual portal download for `DS-002` (WRA 1061) and authenticated EIDC download for `DS-003`.
3. Run the deterministic rule-check script on `DS-005` files before promoting `DS-005` from `QUARANTINED` to `APPROVED`.