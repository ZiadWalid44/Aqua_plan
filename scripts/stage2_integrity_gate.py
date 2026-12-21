"""Stage 2 Step 1 & Step 4: Read-only Workspace Integrity Gate & Decree 182/2025 Inspector."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[1]
INTERIM_DIR = REPO_ROOT / "data" / "interim"
INTERIM_DIR.mkdir(parents=True, exist_ok=True)

EXPECTED_DOCS = [
    "docs/datasets/DATA_SOURCE_REGISTER.md",
    "docs/datasets/DATASET_INSPECTION_REPORT.md",
    "docs/datasets/DATA_DICTIONARY.md",
    "docs/datasets/DATA_PROVENANCE_POLICY.md",
    "docs/datasets/DATA_SCIENTIFIC_SUITABILITY.md",
    "docs/datasets/DATA_GAPS_AND_ACQUISITION_PLAN.md",
    "docs/datasets/DATASET_COVERAGE_MATRIX.md",
    "docs/datasets/DATASET_COMPARISON.md",
    "docs/datasets/DATA_ACQUISITION_LOG.md",
    "docs/datasets/REGULATORY_REFERENCE_EGYPT.md",
    "docs/datasets/FINAL_DATA_PORTFOLIO_SIGNOFF.md",
    "PROJECT_STATUS.md",
]

EXPECTED_RAW_HASHES: dict[str, str] = {
    "data/raw/mendeley_bjcs3rsfph_v1_data.xlsx": "d14ca4eb737a77d2aa139f4a36f86cfffb87976dfcd15f0177f669a438c83281",
    "data/raw/ds004_moringa_zenodo_21652410/DataSet.xlsx": "b6195ae967fd027af62c450c505b2d71be208c6577d22d96f9bb303d4c807bbe",
    "data/raw/ds004_moringa_zenodo_21652410/README.txt": "6083c91e748649771e9d667578f1a174b3cd170b23f3f8d85132c85a79d4dd37",
    "data/raw/ds005_baghdad_zenodo_22817262/kadhimiya_operational_water_quality_2022_2026.xlsx": "501d8ba73b969a66476697ae2b6efed1cf9bf731fd161d06c6139085ae743517",
    "data/raw/ds005_baghdad_zenodo_22817262/karama_operational_water_quality_2022_2026.xlsx": "cf792bdabea50a7caf79e1e226fe542d1d38676d51fa5b4b4a14f9c5bd2c3a26",
    "data/raw/ds005_baghdad_zenodo_22817262/resafa_operational_water_quality_2022_2026.xlsx": "4a56d926fc842801aec588a081ecceda3add06ba9783e0a11ae80b00b1c52ecc",
    "data/raw/ds005_baghdad_zenodo_22817262/tarmyya_operational_water_quality_2022_2026.xlsx": "6358527fcbfe0c513deb46f9b432f4f8004376a6271b4fa9d7bca5cea88027a8",
    "data/raw/ds005_baghdad_zenodo_22817262/jar_test_alum_dosing_data.xlsx": "8dac3ef529b32ca49ee7dcab5f07add5b864efac08c3b82cecfe2bd98a4f56b3",
    "data/raw/ds005_baghdad_zenodo_22817262/alum_and_polymer_dosing_reference.xlsx": "1d01eb0f35744c983f71d3e086f8ac3a4af2923f6afee86053b2a543b6197d56",
    "data/raw/ds005_baghdad_zenodo_22817262/chlorine_dose_target_rules.xlsx": "6ab2f9c90d40f887bceb56fdcc312f82565bc2a831e9b2003272efdcc288b355",
    "data/raw/ds005_baghdad_zenodo_22817262/dosing_pump_settings.xlsx": "14404f23e9a0343025ebd058c36fed2c1e5619622c6c48ba2208ba31d8b7ab9a",
    "data/raw/ds005_baghdad_zenodo_22817262/drinking_water_reference_limits.xlsx": "0e686ef226c75311e68cbf8afbe588a0a365b0ed9b7708536f3c683edb3eb6eb",
    "data/raw/ds005_baghdad_zenodo_22817262/station_capacity_and_chemical_consumption.xlsx": "c4f872c4d3d2fd69b43f6931afbb6d8f4a8630fe68d296871009827b1e05a881",
    "data/raw/ds005_baghdad_zenodo_22817262/data_dictionary.xlsx": "13e7449bbc3ed103104c0e7bb9d386ed71d067c807f1f143dfdc2b52a1ed2ce5",
    "data/raw/ds005_baghdad_zenodo_22817262/README.md": "3796e3a49921b0b82c002c5119f40000e70baffed3f63cb370c73424c68df766",
}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest().lower()


def inspect_decree_pdf(pdf_path: Path) -> dict[str, Any]:
    if not pdf_path.exists():
        return {"exists": False, "status": "MISSING_PDF"}
    result: dict[str, Any] = {
        "exists": True,
        "size_bytes": pdf_path.stat().st_size,
        "sha256": sha256_file(pdf_path),
        "extractor_used": None,
        "page_count": 0,
        "extracted_text_chars": 0,
        "is_scanned_image_only": True,
        "pages_preview": [],
    }
    try:
        import pypdf  # type: ignore

        reader = pypdf.PdfReader(str(pdf_path))
        result["extractor_used"] = "pypdf"
        result["page_count"] = len(reader.pages)
        total_chars = 0
        for idx, page in enumerate(reader.pages, start=1):
            txt = (page.extract_text() or "").strip()
            total_chars += len(txt)
            result["pages_preview"].append({"page": idx, "chars": len(txt), "snippet": txt[:300]})
        result["extracted_text_chars"] = total_chars
        result["is_scanned_image_only"] = total_chars < 200
    except Exception as exc:
        result["extractor_error"] = str(exc)
    return result


def run_audit() -> dict[str, Any]:
    docs_check = {
        rel: {"exists": (REPO_ROOT / rel).exists(), "size_bytes": (REPO_ROOT / rel).stat().st_size if (REPO_ROOT / rel).exists() else 0}
        for rel in EXPECTED_DOCS
    }
    ext_targets = REPO_ROOT / "data/external_sources/global_regulatory_targets.json"
    decree_pdf = REPO_ROOT / "data/external_sources/egypt_decree_182_2025/egypt_decree_182_2025_gazette_156.pdf"

    raw_checks: list[dict[str, Any]] = []
    for rel, expected_sha in EXPECTED_RAW_HASHES.items():
        fpath = REPO_ROOT / rel
        if not fpath.exists():
            raw_checks.append({"path": rel, "status": "MISSING", "expected_sha256": expected_sha})
            continue
        actual_sha = sha256_file(fpath)
        entry: dict[str, Any] = {
            "path": rel,
            "size_bytes": fpath.stat().st_size,
            "expected_sha256": expected_sha,
            "actual_sha256": actual_sha,
            "hash_match": actual_sha == expected_sha,
            "status": "VERIFIED" if actual_sha == expected_sha else "HASH_MISMATCH",
            "sheets": {},
        }
        if fpath.suffix.lower() in {".xlsx", ".xls"}:
            xl = pd.ExcelFile(fpath)
            for sheet in xl.sheet_names:
                df = pd.read_excel(fpath, sheet_name=sheet)
                num_ranges = {}
                for col in df.select_dtypes(include="number").columns:
                    s = df[col].dropna()
                    if not s.empty:
                        num_ranges[str(col)] = {"min": float(s.min()), "max": float(s.max())}
                entry["sheets"][sheet] = {
                    "rows": int(len(df)),
                    "cols": int(len(df.columns)),
                    "headers": [str(c) for c in df.columns],
                    "dtypes": {str(k): str(v) for k, v in df.dtypes.items()},
                    "missing_total": int(df.isna().sum().sum()),
                    "duplicate_rows": int(df.duplicated().sum()),
                    "numeric_ranges": num_ranges,
                }
        raw_checks.append(entry)

    audit = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "stage1_checks": {
            "backend_dir": (REPO_ROOT / "backend").exists(),
            "frontend_dir": (REPO_ROOT / "frontend").exists(),
            "alembic_dir": (REPO_ROOT / "backend/alembic").exists(),
            "global_regulatory_targets_json": ext_targets.exists(),
        },
        "documentation_files": docs_check,
        "decree_182_2025_pdf": inspect_decree_pdf(decree_pdf),
        "raw_files": raw_checks,
    }
    out_path = INTERIM_DIR / "stage2_integrity_audit.json"
    out_path.write_text(json.dumps(audit, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Stage 2 Integrity Audit written to {out_path}")
    print(f"PDF is_scanned_image_only: {audit['decree_182_2025_pdf'].get('is_scanned_image_only')} (chars={audit['decree_182_2025_pdf'].get('extracted_text_chars')})")
    return audit


if __name__ == "__main__":
    run_audit()