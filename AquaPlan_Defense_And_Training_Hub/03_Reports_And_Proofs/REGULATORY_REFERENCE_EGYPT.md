# Egyptian Regulatory Reference — Minister of Health & Population Decree No. 182 of 2025

## 1. Legal Authority & Effective Date
- **Official Instrument:** Minister of Health and Population Decree No. 182 of 2025 (*قرار وزير الصحة والسكان رقم 182 لسنة 2025 بشأن المواصفات والمعايير اللازم توافرها لاعتبار المياه صالحة للشرب وللاستعمال الآدمي*).
- **Publication & Effective Dates:** Published in *Al-Waqa'i' al-Misriyya* (Official Gazette), Issue No. 156 on **17 July 2025**; **effective 18 July 2025** (Article 4).
- **Supersession Clause:** Article 4 explicitly revokes any prior conflicting decree, superseding **Decree No. 458 of 2007**.
- **Competent Testing Authority:** Central Public Health Laboratories (MoHP) and affiliated governorate joint laboratories (Article 2).
- **Local Archive Path:** `data/external_sources/egypt_decree_182_2025/egypt_decree_182_2025_gazette_156.pdf` (`3,587,756 bytes`)

## 2. Verified Provisions vs. Pending Local PDF Table Extraction
> **Verification Rule:** Only provisions directly verified from the published Gazette text are marked `VERIFIED_FROM_GAZETTE_TEXT`. Full numerical parameter tables and Annex 2 rules inside the scanned Arabic Gazette PDF must be extracted locally from `egypt_decree_182_2025_gazette_156.pdf` before hardcoding updates into Stage 2 `threshold_profiles`.

| Parameter / Requirement | Decree 182/2025 Value / Rule | Decree 458/2007 Baseline | Category & Sampling Context | Monitoring Frequency (Annex 1) | Verification Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **pH** | `6.5 – 8.5` (unitless) | `6.5 – 8.5` | Chemical / Physical — Treated potable water | Routine on all samples | `VERIFIED_FROM_GAZETTE_TEXT` |
| **Color & Taste** | Colorless (`معدوم اللون`) & acceptable taste (`مقبول الطعم`) | Colorless & acceptable taste | Physical / Aesthetic — Treated potable water | Routine on all samples | `VERIFIED_FROM_GAZETTE_TEXT` |
| **Biological / Microbiological Indicators** | Compliant with Decree 182/2025 biological tables | Absent in 100 mL (*E. coli* / thermotolerant coliforms) | Microbiological — Plant outlet & distribution network | Routine on all samples (`ملحق 1 - بند 1`) | `VERIFIED_FROM_GAZETTE_TEXT` (frequency) / `PENDING_LOCAL_PDF_TABLE_EXTRACTION` (exact table text) |
| **Ammonia, Nitrite, Nitrate** | Compliant with Decree 182/2025 chemical tables | Ammonia `≤ 0.5 mg/L`, Nitrite `≤ 0.2 mg/L`, Nitrate `≤ 45 mg/L` | Chemical — Treated potable water | Routine on all samples (`ملحق 1 - بند 1`) | `VERIFIED_FROM_GAZETTE_TEXT` (frequency) / `PENDING_LOCAL_PDF_TABLE_EXTRACTION` (exact limits) |
| **Turbidity** | Extract exact table limit from Gazette Issue 156 | `≤ 1.0 NTU` (plant outlet) | Physical — Filtered / treated plant outlet | Routine on all samples (`ملحق 1 - بند 1`) | `PENDING_LOCAL_PDF_TABLE_EXTRACTION` |
| **Free Residual Chlorine** | Extract exact table limit & Annex 2 network rules | `0.2 – 0.5 mg/L` network (`≤ 5.0 mg/L` max) | Disinfectant residual — Outlet & distribution | Routine / self-surveillance (`ملحق 1 & 2`) | `PENDING_LOCAL_PDF_TABLE_EXTRACTION` |
| **Health-Significant Heavy Metals** | Extract exact table limits from Gazette Issue 156 | `Al ≤ 0.20`, `Fe ≤ 0.30`, `Mn ≤ 0.40`, `Pb ≤ 0.01 mg/L` | Chemical (Health) — Plant outlets (filtered, groundwater, blended, desalination) | At least once every 6 months (`ملحق 1 - بند 2أ`) | `VERIFIED_FROM_GAZETTE_TEXT` (frequency) / `PENDING_LOCAL_PDF_TABLE_EXTRACTION` (exact limits) |
| **Organic Compounds** | Extract exact table limits from Gazette Issue 156 | `TTHM ≤ 100 µg/L` | Chemical (Organic) — All water sources | At least once every 6 months (`ملحق 1 - بند 2ب`) | `VERIFIED_FROM_GAZETTE_TEXT` (frequency) / `PENDING_LOCAL_PDF_TABLE_EXTRACTION` (exact limits) |
| **Radiological Parameters** | Tested by Atomic Energy Authority | Gross alpha/beta limits | Radiological — Source & treated water | Per Atomic Energy Authority schedule (`ملحق 1 - بند 3`) | `VERIFIED_FROM_GAZETTE_TEXT` (jurisdiction) |