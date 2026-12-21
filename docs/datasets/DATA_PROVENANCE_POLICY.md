# Data Provenance & Integrity Policy — AquaPlan (Updated Portfolio Sprint)

## 1. Six Mandatory Dataset Classifications
1. `full_scale_measured`: Direct operational logs from full-scale municipal DWTPs (`DS-001`; main log of `DS-005` pending rule-leakage check).
2. `pilot_measured`: Sensor and grab-sample measurements from pilot/decentralised trials (`DS-003`).
3. `laboratory_measured`: Controlled bench-scale jar-test experiments (`DS-002`, `DS-004`, jar-test annex of `DS-005`).
4. `simulated`: Outputs from mechanistic process simulators (e.g., Stimela).
5. `derived`: Values computed via deterministic formulas or supplied dosing lookup tables (e.g., rule-based target columns in `DS-005` annexes).
6. `reference_only`: Regulatory limits, pump lookup charts, and published summary tables.

## 2. Portfolio Isolation Rules
1. **No Cross-Dataset Merging:** `DS-001` through `DS-005` must remain separate raw files in `data/raw/` and separate logical datasets in SQLite (`datasets` table).
2. **Coagulant Family Isolation:** `DS-004` (*Moringa oleifera* natural coagulant) must never be merged into inorganic coagulant (`alum`/`PACl`) regression targets.
3. **Filtration Technology Isolation:** `DS-003` (ultrafiltration trial) must never be pooled with conventional rapid sand filtration effluent targets (`DS-001`).
4. **Quarantine on `DS-005`:** No ML model may train on `DS-005` until file-level inspection confirms whether dosing columns are actual plant measurements or rule-generated targets (`R² = 1.0` deterministic step-function test).