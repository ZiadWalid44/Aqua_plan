"""Read-only multi-dataset inspector for AquaPlan Portfolio Sprint (DS-001 through DS-005)."""

import hashlib
import json
from pathlib import Path
import pandas as pd

RAW_DIR = Path("data/raw")
INTERIM_DIR = Path("data/interim")
INTERIM_DIR.mkdir(parents=True, exist_ok=True)


def profile_dataframe(df: pd.DataFrame) -> dict:
    cols = []
    for col in df.columns:
        s = df[col]
        is_num = pd.api.types.is_numeric_dtype(s)
        cols.append({
            "column_name": str(col),
            "dtype": str(s.dtype),
            "missing_count": int(s.isna().sum()),
            "missing_pct": round(float(s.isna().mean() * 100), 2),
            "unique_count": int(s.nunique(dropna=True)),
            "min": float(s.min()) if is_num and s.notna().any() else None,
            "max": float(s.max()) if is_num and s.notna().any() else None,
            "mean": round(float(s.mean()), 4) if is_num and s.notna().any() else None,
            "median": round(float(s.median()), 4) if is_num and s.notna().any() else None,
        })
    return {
        "rows": int(len(df)),
        "columns": int(len(df.columns)),
        "duplicate_rows": int(df.duplicated().sum()),
        "column_details": cols,
    }


def main() -> None:
    inventory = []
    for path in sorted(RAW_DIR.rglob("*")):
        if not path.is_file():
            continue
        entry = {
            "relative_path": str(path).replace("\\", "/"),
            "size_bytes": path.stat().st_size,
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "tables": {},
        }
        ext = path.suffix.lower()
        try:
            if ext in {".xlsx", ".xls"}:
                xl = pd.ExcelFile(path)
                for sheet in xl.sheet_names:
                    entry["tables"][sheet] = profile_dataframe(xl.parse(sheet))
            elif ext == ".csv":
                entry["tables"]["csv_default"] = profile_dataframe(pd.read_csv(path))
            else:
                entry["note"] = "Non-spreadsheet file (e.g., PDF/ZIP/TXT); inspect manually or extract archive."
        except Exception as exc:
            entry["parse_error"] = str(exc)
        inventory.append(entry)

    out = INTERIM_DIR / "portfolio_sprint_inspection.json"
    out.write_text(json.dumps(inventory, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Inspected {len(inventory)} file(s). Saved report to {out}")


if __name__ == "__main__":
    main()