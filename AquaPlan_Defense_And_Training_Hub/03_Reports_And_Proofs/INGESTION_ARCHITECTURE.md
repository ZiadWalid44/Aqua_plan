# Stage 2 Ingestion Architecture — AquaPlan

## 1. Three-Layer Logical Separation
1. **Raw Layer (`data/raw/`):** Immutable original files tracked by `file_sha256`.
2. **Staging Layer (`ingestion_runs` + `staging_measurements`):** Captures 100% of parsed rows (`source_row_number`, `raw_payload_json`, `row_sha256`, `validation_status` in `{ACCEPTED, WARNING, ERROR}`). Zero rows are silently dropped.
3. **Normalized Layer (`normalized_measurements`):** Promotes only `ACCEPTED` and `WARNING` staging rows with mandatory domain isolation columns (`provenance_class`, `coagulant_family`, `filtration_technology`, `station_id`, `units_metadata_json`).