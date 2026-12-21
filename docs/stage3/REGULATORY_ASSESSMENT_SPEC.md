# Stage 3 Egyptian Regulatory Assessment Specification (`EGY_DECREE_182_2025`)

## 1. Strict Compliance Gating Rules
- **Default Active Profile:** `EGY_DECREE_182_2025` (Minister of Health & Population Decree No. 182 of 2025, effective 18 July 2025).
- **Revoked Historical Profile:** `EGY_DECREE_458_2007_HISTORICAL` is explicitly blocked from active compliance evaluation.
- **Enabled Benchmark (`is_compliance_enabled = True`):** Only `final_ph` (`6.5 – 8.5 pH_units`, verified from published Gazette Issue 156 text) evaluates to `COMPLIANT` or `NON_COMPLIANT` when sampled at `treated_outlet` or `distribution_network`.
- **Unverified Benchmarks (`is_compliance_enabled = False`):** `final_turbidity_ntu`, `free_chlorine_mg_l`, and `residual_aluminum_mg_l` remain `PENDING_OCR_VERIFICATION` and always return `NOT_ASSESSED`.
- **Mandatory Report Scope Notice:** Every assessment report includes the statement that compliance could only be assessed for verified parameters and does not constitute a complete drinking-water safety determination.