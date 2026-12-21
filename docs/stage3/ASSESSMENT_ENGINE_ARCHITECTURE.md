# Stage 3 Water Quality Assessment Engine Architecture — AquaPlan

## 1. Architectural Separation
- **Deterministic Backend Core (`backend/app/services/assessment/`):** All unit conversions, validation rules, Egyptian regulatory gating, engineering rule evaluations, and uncertainty/abstention states execute exclusively in Python on the backend. The React UI performs zero scientific calculations.
- **Persistence & Traceability (`backend/app/database/stage3_models.py`):** Submitted samples (`assessment_samples`) and generated assessments (`assessment_reports`) receive immutable identifiers (`SMP-*`, `RPT-*`) linked to engine version `stage3-v1.0.0`.
- **Stage 2 Isolation Preservation:** Stage 2 `EXCLUDED_WARNING_UNAPPROVED` rows are blocked from Stage 3 evaluation unless explicitly approved and opted in by an authorized caller; *Moringa* (`DS-004`) and UF (`DS-006`) records remain isolated from conventional sand-filtration baselines.