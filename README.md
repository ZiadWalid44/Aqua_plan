# AquaPlan — Offline AI-Assisted Decision Support & 3D Digital Twin for Surface-Water Treatment

**AquaPlan** is a 100% offline, air-gapped decision-support workstation designed for Egyptian surface-water treatment plants. It unifies deterministic hydraulic engineering rules (Metcalf & Eddy, Egyptian Decree **182/2025**), machine-learning coagulant forecasting, citizen complaint triage, and an interactive 3D pipeline Digital Twin.

---

## Key Capabilities

- **Tamper-Proof Lab Ingestion:** Automated Excel/CSV ingestion with **SHA-256** checksum validation and anomaly/warning isolation.
- **Regulatory Compliance Gate:** Enforces **Egyptian Decree 182/2025** limits (Filtered Turbidity ≤ 1.0 NTU, pH 6.5–8.5, Free Chlorine 0.20–0.50 mg/L).
- **Hybrid Intelligence Engine:**
  - **AI Forecasting:** Recursive Random Forest + Conformal Prediction (trained on benchmark `DS-001`) providing multi-day Alum dosage forecasts with statistical min/max safety bounds.
  - **Deterministic Hydraulics & OPEX Optimizer:** Metcalf & Eddy equations (HRT, SOR ≤ 36 m/d, Rapid Sand Filtration 5–10 m/h) paired with a Constrained Grid Search to minimize chemical cost (`EGP/m³`).
  - **24h SCADA Storm Replay:** Dynamically adapts dosing during simulated turbidity surges (18–98 NTU).
- **GIS Citizen Complaint Triage:** Human-in-the-loop incident clustering by village branch with one-click **Simulate Fix**.
- **3D Pipe Digital Twin & Pollution Radar:** Interactive HTML5 Canvas 3D pipe fly-through with leak localization, nearest manhole access dispatch, and upstream chemical-fingerprinting radar (Factories, Farms, Illegal Dumping).

---

## Tech Stack

| Layer | Technologies |
| :--- | :--- |
| **Backend** | Python, FastAPI, SQLite (WAL mode), scikit-learn, pytest |
| **Frontend** | React, TypeScript, Vite, Tailwind CSS, HTML5 Canvas 3D, Vitest |
| **Architecture** | 100% Local / Air-Gapped (`127.0.0.1`) — Zero cloud dependency |

---

## Quick Start (Local)

### 1. Backend
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload
@'
# AquaPlan — Offline AI-Assisted Decision Support & 3D Digital Twin

**AquaPlan** is a 100% offline, air-gapped decision-support workstation for Egyptian surface-water treatment plants. It combines deterministic hydraulic engineering rules (Metcalf & Eddy, Egyptian Decree **182/2025**), ML coagulant forecasting, GIS citizen complaint triage, and an interactive 3D pipeline Digital Twin.

## Key Capabilities
- **Tamper-Proof Lab Ingestion:** Excel/CSV ingestion with SHA-256 checksums and anomaly isolation.
- **Compliance Gate:** Enforces Egyptian Decree 182/2025 (Filtered Turbidity <= 1.0 NTU, pH 6.5-8.5, Free Chlorine 0.20-0.50 mg/L).
- **Hybrid Intelligence:** Recursive Random Forest + Conformal Prediction (DS-001) paired with Metcalf & Eddy hydraulics and a Constrained Grid Search OPEX optimizer (`EGP/m3`).
- **24h SCADA Storm Replay:** Dynamic dosing adaptation during turbidity surges (18-98 NTU).
- **GIS Triage & 3D Digital Twin:** Village complaint clustering with one-click Simulate Fix, HTML5 Canvas 3D pipe fly-through, and upstream pollution radar.

## Tech Stack
- **Backend:** Python, FastAPI, SQLite (WAL), scikit-learn, pytest (`35/35` passing)
- **Frontend:** React, TypeScript, Vite, Tailwind CSS, HTML5 Canvas 3D, Vitest (`6/6` passing)

## Quick Start
1. Activate venv and install: `pip install -r requirements.txt`
2. Build frontend: `cd frontend && npm install && npm run build && cd ..`
3. Run server: `.\.venv\Scripts\uvicorn.exe backend.app.main:app --host 127.0.0.1 --port 8000`

## Team
- **Department:** Computer Engineering (CES), Badr University in Cairo (BUC)
- **Students:** Ziad Walid Ali (2022003974), Youssef Hossny Elmoghazy (2024033097)
- **Supervisor:** Dr. Nihal Hossny
