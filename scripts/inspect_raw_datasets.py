"""Read-only column-level inspector for acquired datasets in data/raw/."""

import hashlib
import json
from pathlib import Path
import pandas as pd

RAW_DIR = Path("data/raw")
INTERIM_DIR = Path("data/interim")
INTERIM_DIR.mkdir(parents=True, exist_ok=True)


def inspect_tabular_file(file_path: Path) -> dict:
    sha256 = hashlib.sha256(file_path.read_bytes()).hexdigest()
    report = {
        "filename": file_path.name,
        "size_bytes": file_path.stat().st_size,
        "sha256": sha256,
        "sheets": {},
    }

    if file_path.suffix.lower() in {".xlsx", ".xls"}:
        excel = pd.ExcelFile(file_path)
        sheets = {name: excel.parse(name) for name in excel.sheet_names}
    elif file_path.suffix.lower() == ".csv":
        sheets = {"default": pd.read_csv(file_path)}
    else:
        report["note"] = "Non-tabular format; manual inspection required."
        return report

    for sheet_name, df in sheets.items():
        cols_info = []
        for col in df.columns:
            series = df[col]
            is_num = pd.api.types.is_numeric_dtype(series)
            cols_info.append({
                "column_name": str(col),
                "dtype": str(series.dtype),
                "missing_count": int(series.isna().sum()),
                "missing_pct": round(float(series.isna().mean() * 100), 2),
                "unique_count": int(series.nunique(dropna=True)),
                "min": float(series.min()) if is_num and series.notna().any() else None,
                "max": float(series.max()) if is_num and series.notna().any() else None,
                "mean": round(float(series.mean()), 4) if is_num and series.notna().any() else None,
                "median": round(float(series.median()), 4) if is_num and series.notna().any() else None,
            })

        report["sheets"][sheet_name] = {
            "row_count": int(len(df)),
            "column_count": int(len(df.columns)),
            "duplicate_rows": int(df.duplicated().sum()),
            "columns": cols_info,
        }

    return report


def main() -> None:
    results = [inspect_tabular_file(f) for f in sorted(RAW_DIR.iterdir()) if f.is_file()]
    out_path = INTERIM_DIR / "raw_dataset_inspection.json"
    out_path.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Inspected {len(results)} file(s). Output saved to {out_path}")


if __name__ == "__main__":
    main()