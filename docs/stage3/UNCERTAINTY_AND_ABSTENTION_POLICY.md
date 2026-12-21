# Stage 3 Uncertainty and Abstention Policy

- **No Synthetic Confidence Scores:** Uses deterministic states (`ASSESSED`, `PARTIALLY_ASSESSED`, `INSUFFICIENT_DATA`, `OUT_OF_DOMAIN`) and provenance labels (`VERIFIED_REGULATORY`, `MEASURED_OPERATIONAL`, `LABORATORY_MEASURED`, `ENGINEERING_REFERENCE`, `INFERRED_UNVERIFIED`, `INSUFFICIENT_EVIDENCE`).
- **Explicit Abstentions:**
  1. `ABSTAIN_DISINFECTION_CT`: Free chlorine speciation (`HOCl`/`OCl-`) never implies `CT` compliance without residual chlorine, contact time, and `T10`.
  2. `ABSTAIN_PATHOGEN_REMOVAL`: No pathogen removal claim without paired microbiological data.
  3. `PENDING_DECREE_182_2025_OCR_LIMITS`: Unextracted table limits in `EGY_DECREE_182_2025` remain `NOT_ASSESSED`.
  4. `OUT_OF_VALIDATED_DATASET_DOMAIN`: Flags extrapolation outside specific dataset envelopes (`DS-001`, `DS-005`, `DS-009`) without asserting water unsafety.