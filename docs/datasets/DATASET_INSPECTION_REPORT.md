# Dataset Inspection Report — AquaPlan Portfolio Sprint

## 1. DS-001 — Mendeley Full-Scale Operational Data (`10.17632/bjcs3rsfph.1`)
- **Status:** Acquired, unmodified (`118,682 bytes`, SHA-256: `d14ca4eb737a77d2aa139f4a36f86cfffb87976dfcd15f0177f669a438c83281`), approved by System Architect.
- **Contents:** Sheet 1 (`最终数据`): `1,704` daily rows (`2021-01-01` onward) × `10` columns (`0%` missing, `0` duplicates); Sheet 2 (`异常统计`): `24` rows × `3` columns (aggregate anomaly counts `0–48` and percentages `0.00%–2.82%`).
- *(Full column statistics preserved from Phase 2 audit without alteration).*

## 2. DS-002 — Water Research Australia Project 1061 (`10.25954/8JB6-VY60`)
- **Metadata Verified:** Associated with *Characterisation of DBP Formation for Water Quality Management — Stage 2* (SA Water & Water Research Australia; PI AsPr Mary Drikas, Dr Andrew Humpage, Emma Sawade; UniSA handle `11541.1/42e7ee0094f244579b7c2960a546513d`).
- **Classification:** `laboratory_measured` (bench-scale jar-test coagulation and DBP characterization).
- **Local File Status:** Pending local placement into `data/raw/ds002_wra_1061/` and parsing via `scripts/inspect_portfolio_sprint.py`.

## 3. DS-003 — UK Decentralised Drinking Water Treatment Trial (`10.5285/98148025-e8ef-40f9-907e-dae8b28106d2`)
- **Metadata Verified:** Fox, B.G., Thorn, R.M.S., Clayton, G.E., & Reynolds, D.M. (2022), NERC EDS EIDC. 12-week trial (November 2019 – February 2020) featuring 5-minute operational telemetry (flow, free chlorine, ORP) and multi-point water quality (chemical, metals, microbiological, and disinfection by-product assays).
- **Classification:** `pilot_measured` (decentralised low-maintenance trial system incorporating **ultrafiltration**).
- **Process Compatibility Restriction:** Ultrafiltration membrane rejection mechanics differ fundamentally from conventional gravity sedimentation + rapid sand filtration (`DS-001`). Do not equate membrane permeate turbidity/pathogen removal with conventional sand filter effluent.
- **Access Limitation:** EIDC catalogue requires authenticated user download; queued for manual retrieval into `data/raw/ds003_ceh_decentralised_uk/`.

## 4. DS-004 — *Moringa oleifera* River-Water Jar Test Dataset (`10.5281/zenodo.21652410`)
- **Metadata Verified:** Clainer Bravin Donadel & Danieli Soares de Oliveira (2026), Instituto Federal do Espírito Santo (IFES), Zenodo record `21652410`. Experimental jar-test dataset evaluating *Moringa oleifera* natural coagulant concentration, rapid/slow mixing speed and duration, sedimentation time, and turbidity removal across experimental replicates.
- **Classification:** `laboratory_measured` (bio-coagulant jar tests).
- **Segregation Mandate:** Must remain in an isolated `natural_coagulant` category and never be pooled with inorganic metal-salt (`alum` / `PACl`) dosage labels.

## 5. DS-005 — Baghdad Multi-Station Drinking-Water Dataset (`10.5281/zenodo.22817262`)
- **Metadata Verified:** Zenodo record `22817262` (published September 17, 2026). Comprises `4,810` station-day observations across `17` variables spanning **1 January 2022 through 1 January 2026** for four full-scale Baghdad DWTPs (**Kadhimiya, Karama, Resafa, and Tarmyya [Al-Karkh]**), bundled with supporting reference tables:
  - Jar-test alum dosing data (`laboratory_measured`)
  - Operational alum and polymer dosing rules (`derived` / `reference-only`)
  - Chlorine-dose target rules (`derived` / `reference-only`)
  - Station capacities and chemical consumption (`full_scale_measured` / `reference-only`)
  - Dosing-pump settings & drinking-water reference limits (`reference-only`)
- **Critical Provenance Warning (Not Approved for ML Training Yet):** Because the repository explicitly includes *"operational alum and polymer dosing rules"* and *"chlorine-dose target rules"* alongside the 4,810 station-day records, local inspection must verify whether the dosing columns in the main station-day table are actual measured operator/meter logs or deterministic outputs generated from those supplied rule tables.