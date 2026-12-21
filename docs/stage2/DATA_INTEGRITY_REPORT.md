# Stage 2 Data Integrity & Bootstrap Execution Report — AquaPlan

## 1. Raw File Immutability & SHA-256 Gate
- All 15 local raw files (`DS-001`, `DS-004`, `DS-005`) were verified on disk in read-only mode (`rb`) with exact SHA-256 matches against `docs/datasets/DATA_ACQUISITION_LOG.md` (`data/interim/stage2_integrity_audit.json`).
- Sheet-name heterogeneity (`最终数据` in `DS-001`; `Planilha1` in `DS-004`; `Unified` in `DS-005/resafa` vs. `Sheet1` in `kadhimiya`/`karama`/`tarmyya`) is handled deterministically without modifying raw files.
- Inferred units (`°C`, `m³/d`, `NTU`, `mg/L`) and unconfirmed coagulant chemical species in `DS-001` remain tagged `inferred_unverified` in `units_metadata_json`.

## 2. Actual Local Bootstrap Execution Evidence (`data/interim/stage2_bootstrap_evidence.json`)
Idempotency was verified by executing `bootstrap_local_portfolio` twice consecutively against the persistent SQLite database (`dec4dfa1df20_0003_stage2_eligibility_and_reg_safety`), producing exactly 6 unique `IngestionRun` records (`10,042` total source rows; `10,041` `ELIGIBLE` rows; `1` `EXCLUDED_WARNING_UNAPPROVED` row in `tarmyya`; `0` `ERROR` rows):

| Dataset | Source File | Sheet | Import Run ID | Source Rows | Accepted | Warning | Error | Normalized Total (Default Eligible) | In-File Duplicates | File SHA-256 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **DS-001** | `mendeley_bjcs3rsfph_v1_data.xlsx` | `最终数据` | `1` | `1,704` | `1,704` | `0` | `0` | `1,704` (`1,704`) | `0` | `d14ca4eb737a77d2aa139f4a36f86cfffb87976dfcd15f0177f669a438c83281` |
| **DS-004** | `DataSet.xlsx` | `Planilha1` | `2` | `3,528` | `3,528` | `0` | `0` | `3,528` (`3,528`) | `0` | `b6195ae967fd027af62c450c505b2d71be208c6577d22d96f9bb303d4c807bbe` |
| **DS-005** | `kadhimiya_operational_water_quality_2022_2026.xlsx` | `Sheet1` | `3` | `1,224` | `1,224` | `0` | `0` | `1,224` (`1,224`) | `0` | `501d8ba73b969a66476697ae2b6efed1cf9bf731fd161d06c6139085ae743517` |
| **DS-005** | `karama_operational_water_quality_2022_2026.xlsx` | `Sheet1` | `4` | `1,130` | `1,130` | `0` | `0` | `1,130` (`1,130`) | `0` | `cf792bdabea50a7caf79e1e226fe542d1d38676d51fa5b4b4a14f9c5bd2c3a26` |
| **DS-005** | `resafa_operational_water_quality_2022_2026.xlsx` | `Unified` | `5` | `1,250` | `1,250` | `0` | `0` | `1,250` (`1,250`) | `0` | `4a56d926fc842801aec588a081ecceda3add06ba9783e0a11ae80b00b1c52ecc` |
| **DS-005** | `tarmyya_operational_water_quality_2022_2026.xlsx` | `Sheet1` | `6` | `1,206` | `1,205` | `1` | `0` | `1,206` (`1,205`) | `0` | `6358527fcbfe0c513deb46f9b432f4f8004376a6271b4fa9d7bca5cea88027a8` |

## 3. Downstream Eligibility & Isolation Policy
- **`ACCEPTED` (`eligibility_status = ELIGIBLE`):** Eligible by default for analytical queries, training datasets, prediction inputs, and compliance calculations (`query_eligible_normalized_measurements`).
- **`WARNING` (`eligibility_status = EXCLUDED_WARNING_UNAPPROVED`):** Retained in staging and normalized tables for auditability (such as the 1 out-of-bounds measurement in `DS-005/tarmyya`), but excluded from default analytical/training/prediction/compliance queries unless explicitly approved (`approve_warning_measurement` + `include_approved_warnings=True`).
- **`ERROR`:** Retained in `staging_measurements` for audit; never promoted to `normalized_measurements`.