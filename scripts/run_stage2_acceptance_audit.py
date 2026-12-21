"""Executes idempotent local portfolio bootstrap on the persistent SQLite DB and outputs exact row/run evidence."""

from __future__ import annotations

import json
from pathlib import Path

from backend.app.api.v1.endpoints.ingestion import LOCAL_PORTFOLIO_FILES, bootstrap_local_portfolio
from backend.app.database.base import SessionLocal
from backend.app.database.stage2_models import IngestionRun, NormalizedMeasurement, RegulatoryBenchmark, StagingMeasurement

REPO_ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    db = SessionLocal()
    try:
        # Run bootstrap twice to prove idempotency on the real local SQLite DB
        bootstrap_local_portfolio(db)
        bootstrap_local_portfolio(db)

        runs = db.query(IngestionRun).order_by(IngestionRun.id.asc()).all()
        print("=== ACTUAL LOCAL BOOTSTRAP EXECUTION EVIDENCE ===")
        print("| Dataset | Station / File | Sheet | Import Run ID | Source Rows | Accepted | Warning | Error | Normalized (Eligible) | Duplicates In-File | File SHA-256 |")
        print("| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |")
        summary_rows = []
        for r in runs:
            norm_total = db.query(NormalizedMeasurement).filter_by(ingestion_run_id=r.id).count()
            norm_eligible = (
                db.query(NormalizedMeasurement)
                .filter_by(ingestion_run_id=r.id, eligibility_status="ELIGIBLE")
                .count()
            )
            report = json.loads(r.validation_report_json)
            dup_count = sum(
                1
                for issue in report.get("sample_issues", [])
                if any("Duplicate row payload" in m for m in issue.get("messages", []))
            )
            print(
                f"| {r.dataset_code} | {r.source_filename} | {r.sheet_name} | {r.id} | "
                f"{r.total_rows} | {r.accepted_rows} | {r.warning_rows} | {r.error_rows} | "
                f"{norm_total} ({norm_eligible}) | {dup_count} | `{r.file_sha256}` |"
            )
            summary_rows.append({
                "dataset_code": r.dataset_code,
                "source_filename": r.source_filename,
                "sheet_name": r.sheet_name,
                "run_id": r.id,
                "total_rows": r.total_rows,
                "accepted_rows": r.accepted_rows,
                "warning_rows": r.warning_rows,
                "error_rows": r.error_rows,
                "normalized_total": norm_total,
                "normalized_eligible": norm_eligible,
                "file_sha256": r.file_sha256,
            })

        benchmarks = db.query(RegulatoryBenchmark).order_by(RegulatoryBenchmark.id.asc()).all()
        print("\n=== REGULATORY BENCHMARK COMPLIANCE GATE STATUS ===")
        for b in benchmarks:
            print(
                f"- {b.standard_code} | {b.parameter_code} | limits=({b.min_limit}, {b.max_limit}) {b.unit} | "
                f"status={b.validation_status} | compliance_enabled={b.is_compliance_enabled}"
            )

        out = REPO_ROOT / "data" / "interim" / "stage2_bootstrap_evidence.json"
        out.write_text(json.dumps({"runs": summary_rows}, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"\nSaved JSON evidence to {out}")
    finally:
        db.close()


if __name__ == "__main__":
    main()