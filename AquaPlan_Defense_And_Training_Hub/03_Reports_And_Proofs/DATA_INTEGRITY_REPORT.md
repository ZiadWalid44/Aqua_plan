# Stage 2 Data Integrity Report — AquaPlan

## 1. Raw File Immutability & SHA-256 Gate
- All 15 local raw files in `data/raw/` (`DS-001`, `DS-004`, `DS-005`) were verified on disk with exact SHA-256 matches against `docs/datasets/DATA_ACQUISITION_LOG.md`.
- Sheet-name heterogeneity (`最终数据` in `DS-001`; `Unified` in `DS-005/resafa` vs. `Sheet1` in `karama`/`tarmyya`) is resolved explicitly without altering source workbooks.
- Inferred units (`°C`, `m³/d`, `NTU`, `mg/L`) and unconfirmed coagulant chemical species in `DS-001` are preserved in `units_metadata_json` as `inferred_unverified`.