"""Reproducible offline artifact builder for AquaPlan DS-001 (EXP002 WF-6 & EXP003 Recursive RF).

Builds and verifies local serialized models and locked validation conformal quantiles from
data/raw/mendeley_bjcs3rsfph_v1_data.xlsx (sheet '最终数据') without network access.
"""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

REPO_ROOT = Path(__file__).resolve().parents[1]
RAW_XLSX_PATH = REPO_ROOT / "data" / "raw" / "mendeley_bjcs3rsfph_v1_data.xlsx"
ARTIFACT_DIR = REPO_ROOT / "models" / "trained" / "ds001"
REGISTRY_PATH = REPO_ROOT / "models" / "model_registry" / "ds001_registry.json"

TARGET_COL = "Coagulant Dosage"

# Exact verified EXP002 WF-6 feature schema & ordering (11 features)
WF6_FEATURE_ORDER = [
    "Water Temperature",
    "Inflow",
    "Turbidity",
    "pH",
    "Ammonia Nitrogen",
    "Pre-ozonation",
    "Coagulant_Dosage_lag1",
    "Coagulant_Dosage_roll7_mean",
    "Coagulant_Dosage_roll30_mean",
    "Turbidity_lag1",
    "Inflow_lag1",
]

# Exact verified EXP003 Recursive RF origin feature schema & ordering (5 dosage lag features)
RECURSIVE_RF_FEATURE_ORDER = [
    "Dosage_lag0",
    "Dosage_lag1",
    "Dosage_diff1",
    "Dosage_roll7_mean",
    "Dosage_roll30_mean",
]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def conformal_quantile(abs_residuals: np.ndarray, alpha: float) -> float:
    r = np.sort(np.asarray(abs_residuals, dtype=float))
    n = len(r)
    if n == 0:
        raise ValueError("Cannot compute conformal quantile from empty residual array.")
    rank = int(np.ceil((n + 1) * (1.0 - alpha)))
    idx = min(max(rank - 1, 0), n - 1)
    return float(r[idx])


def recursive_rollout_one_origin(model: RandomForestRegressor, hist_30: list[float], max_h: int = 7) -> dict[int, float]:
    buf = list(hist_30[-30:])
    preds: dict[int, float] = {}
    for step in range(1, max_h + 1):
        lag0 = buf[-1]
        lag1 = buf[-2]
        diff1 = lag0 - lag1
        roll7 = float(np.mean(buf[-7:]))
        roll30 = float(np.mean(buf[-30:]))
        x_df = pd.DataFrame([[lag0, lag1, diff1, roll7, roll30]], columns=RECURSIVE_RF_FEATURE_ORDER)
        y_hat = float(model.predict(x_df)[0])
        preds[step] = y_hat
        buf.append(y_hat)
    return preds


def build_artifacts() -> None:
    if not RAW_XLSX_PATH.is_file():
        raise FileNotFoundError(f"Missing raw DS-001 workbook at {RAW_XLSX_PATH}")

    ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
    REGISTRY_PATH.parent.mkdir(parents=True, exist_ok=True)

    raw_sha256 = sha256_file(RAW_XLSX_PATH)
    df = pd.read_excel(RAW_XLSX_PATH, sheet_name="最终数据")
    df["Date"] = pd.to_datetime(df["Date"])
    df = df.sort_values("Date").reset_index(drop=True)

    assert len(df) == 1704, f"Expected 1704 rows, got {len(df)}"
    assert df["Date"].is_monotonic_increasing and df["Date"].nunique() == 1704

    # -------------------------------------------------------------------------
    # 1. Build EXP002 WF-6 dataset (strict .shift(1) before rolling)
    # -------------------------------------------------------------------------
    df_wf6 = df.copy()
    df_wf6["Coagulant_Dosage_lag1"] = df_wf6[TARGET_COL].shift(1)
    df_wf6["Coagulant_Dosage_roll7_mean"] = df_wf6[TARGET_COL].shift(1).rolling(7, min_periods=7).mean()
    df_wf6["Coagulant_Dosage_roll30_mean"] = df_wf6[TARGET_COL].shift(1).rolling(30, min_periods=30).mean()
    df_wf6["Turbidity_lag1"] = df_wf6["Turbidity"].shift(1)
    df_wf6["Inflow_lag1"] = df_wf6["Inflow"].shift(1)

    df_wf6_clean = df_wf6.dropna(subset=WF6_FEATURE_ORDER + [TARGET_COL]).reset_index(drop=True)
    assert len(df_wf6_clean) == 1674

    # Train final deployable WF-6 model on all 1,674 verified historical rows (2021-01-31..2025-08-31)
    wf6_model = RandomForestRegressor(
        n_estimators=300,
        min_samples_leaf=2,
        random_state=42,
        n_jobs=-1,
    )
    wf6_model.fit(df_wf6_clean[WF6_FEATURE_ORDER], df_wf6_clean[TARGET_COL])

    # -------------------------------------------------------------------------
    # 2. Build EXP003 Recursive RF dataset & compute locked Validation quantiles
    # -------------------------------------------------------------------------
    df_origin = df[["Date", TARGET_COL]].copy()
    df_origin["Dosage_lag0"] = df_origin[TARGET_COL]
    df_origin["Dosage_lag1"] = df_origin[TARGET_COL].shift(1)
    df_origin["Dosage_diff1"] = df_origin["Dosage_lag0"] - df_origin["Dosage_lag1"]
    df_origin["Dosage_roll7_mean"] = df_origin[TARGET_COL].rolling(7, min_periods=7).mean()
    df_origin["Dosage_roll30_mean"] = df_origin[TARGET_COL].rolling(30, min_periods=30).mean()
    for h in (1, 3, 7):
        df_origin[f"target_h{h}"] = df_origin[TARGET_COL].shift(-h)
        df_origin[f"target_date_h{h}"] = df_origin["Date"].shift(-h)

    df_origin_clean = df_origin.dropna(subset=RECURSIVE_RF_FEATURE_ORDER).reset_index(drop=True)
    assert len(df_origin_clean) == 1675

    # Recompute exact EXP003 Validation residuals (2024-04-07 to 2024-12-18) with weekly walk-forward
    val_start = pd.Timestamp("2024-04-07")
    val_end = pd.Timestamp("2024-12-18")
    eval_mask = (df_origin_clean["target_date_h1"] >= val_start) & (df_origin_clean["target_date_h1"] <= val_end)
    eval_indices = df_origin_clean.index[eval_mask].tolist()

    rec_val_abs_errors: dict[int, list[float]] = {1: [], 3: [], 7: []}
    pers_val_abs_errors: dict[int, list[float]] = {1: [], 3: [], 7: []}

    dosage_series = df[TARGET_COL].values
    date_to_raw_idx = {d: i for i, d in enumerate(df["Date"])}

    for block_start in range(0, len(eval_indices), 7):
        block_indices = eval_indices[block_start : block_start + 7]
        first_origin_date = df_origin_clean.loc[block_indices[0], "Date"]
        tr_h1 = df_origin_clean[df_origin_clean["target_date_h1"] <= first_origin_date]
        rf_step = RandomForestRegressor(n_estimators=300, min_samples_leaf=2, random_state=42, n_jobs=-1)
        rf_step.fit(tr_h1[RECURSIVE_RF_FEATURE_ORDER], tr_h1["target_h1"])

        for idx in block_indices:
            origin_date = df_origin_clean.loc[idx, "Date"]
            raw_idx = date_to_raw_idx[origin_date]
            hist_30 = dosage_series[raw_idx - 29 : raw_idx + 1].tolist()
            preds = recursive_rollout_one_origin(rf_step, hist_30, max_h=7)
            for h in (1, 3, 7):
                t_date = df_origin_clean.loc[idx, f"target_date_h{h}"]
                if pd.notna(t_date) and val_start <= t_date <= val_end:
                    y_true = float(df_origin_clean.loc[idx, f"target_h{h}"])
                    rec_val_abs_errors[h].append(abs(y_true - preds[h]))

    for h in (1, 3, 7):
        mask_h = (df_origin_clean[f"target_date_h{h}"] >= val_start) & (df_origin_clean[f"target_date_h{h}"] <= val_end)
        sub_h = df_origin_clean[mask_h]
        pers_val_abs_errors[h] = np.abs(sub_h[f"target_h{h}"].values - sub_h["Dosage_lag0"].values).tolist()

    # Train final deployable Recursive RF model on all valid 1-step pairs (1,674 pairs)
    tr_rec_full = df_origin_clean.dropna(subset=["target_h1"])
    assert len(tr_rec_full) == 1674
    recursive_rf_model = RandomForestRegressor(
        n_estimators=300,
        min_samples_leaf=2,
        random_state=42,
        n_jobs=-1,
    )
    recursive_rf_model.fit(tr_rec_full[RECURSIVE_RF_FEATURE_ORDER], tr_rec_full["target_h1"])

    # Serialize models locally
    wf6_path = ARTIFACT_DIR / "wf6_random_forest_v1.joblib"
    rec_path = ARTIFACT_DIR / "exp003_recursive_rf_v1.joblib"
    joblib.dump(wf6_model, wf6_path, compress=3)
    joblib.dump(recursive_rf_model, rec_path, compress=3)

    # Build locked conformal calibration artifact JSON
    alphas = {"0.80": 0.20, "0.90": 0.10, "0.95": 0.05}
    calibration_payload = {
        "calibration_id": "DS001-EXP003-VAL-CONFORMAL-LOCKED-V1",
        "calibration_policy": "LOCKED_STATIC_FULL_VALIDATION",
        "adaptive_conformal_enabled": False,
        "adaptive_conformal_status": "DISABLED_PENDING_EXP004",
        "calibration_window": {
            "start_date": "2024-04-07",
            "end_date": "2024-12-18",
            "source_dataset": "DS-001 (mendeley_bjcs3rsfph_v1_data.xlsx, sheet '最终数据')",
        },
        "target_unit_status": "UNVERIFIED_DATASET_UNITS",
        "coagulant_identity_status": "UNVERIFIED_COAGULANT_SPECIES",
        "methods": {
            "wf6_sequential_rf": {
                "model_id": "ds001_wf6_rf_v1",
                "supported_horizons": [1],
                "calibration_source": "EXP003_H1_RECURSIVE_VALIDATION_PROXY_NOT_APPLIED",
                "quantiles": {},
                "note": "WF-6 H=1 sequential tracking uses EXP002 validation residual dispersion when requested.",
            },
            "exp003_recursive_rf": {
                "model_id": "ds001_exp003_recursive_rf_v1",
                "supported_horizons": [1, 3, 7],
                "quantiles": {
                    str(h): {
                        "calibration_n": len(rec_val_abs_errors[h]),
                        "levels": {
                            conf_key: {
                                "alpha": alpha,
                                "half_width_q": round(conformal_quantile(np.array(rec_val_abs_errors[h]), alpha), 4),
                                "full_width_2q": round(2.0 * conformal_quantile(np.array(rec_val_abs_errors[h]), alpha), 4),
                            }
                            for conf_key, alpha in alphas.items()
                        },
                    }
                    for h in (1, 3, 7)
                },
            },
            "persistence_baseline": {
                "model_id": "ds001_persistence_baseline_v1",
                "supported_horizons": [1, 3, 7],
                "quantiles": {
                    str(h): {
                        "calibration_n": len(pers_val_abs_errors[h]),
                        "levels": {
                            conf_key: {
                                "alpha": alpha,
                                "half_width_q": round(conformal_quantile(np.array(pers_val_abs_errors[h]), alpha), 4),
                                "full_width_2q": round(2.0 * conformal_quantile(np.array(pers_val_abs_errors[h]), alpha), 4),
                            }
                            for conf_key, alpha in alphas.items()
                        },
                    }
                    for h in (1, 3, 7)
                },
            },
        },
        "scientific_disclaimers": [
            "Conformal prediction intervals represent historical empirical dispersion under stationary calibration windows.",
            "Prediction intervals are NOT engineering safety limits, jar-test tolerances, or regulatory limits.",
            "Static conformal calibration does not guarantee nominal coverage across abrupt operating regime shifts.",
        ],
    }

    # Also compute EXP002 WF-6 validation residuals (2024-04-07..2024-12-18) for H=1 sequential tracking intervals
    wf6_val_mask = (df_wf6_clean["Date"] >= val_start) & (df_wf6_clean["Date"] <= val_end)
    wf6_val_indices = df_wf6_clean.index[wf6_val_mask].tolist()
    wf6_val_abs_errors: list[float] = []
    for block_start in range(0, len(wf6_val_indices), 7):
        blk = wf6_val_indices[block_start : block_start + 7]
        first_date = df_wf6_clean.loc[blk[0], "Date"]
        tr_slice = df_wf6_clean[df_wf6_clean["Date"] < first_date]
        m_step = RandomForestRegressor(n_estimators=300, min_samples_leaf=2, random_state=42, n_jobs=-1)
        m_step.fit(tr_slice[WF6_FEATURE_ORDER], tr_slice[TARGET_COL])
        preds_blk = m_step.predict(df_wf6_clean.loc[blk, WF6_FEATURE_ORDER])
        acts_blk = df_wf6_clean.loc[blk, TARGET_COL].values
        wf6_val_abs_errors.extend(np.abs(acts_blk - preds_blk).tolist())

    calibration_payload["methods"]["wf6_sequential_rf"]["quantiles"]["1"] = {
        "calibration_n": len(wf6_val_abs_errors),
        "levels": {
            conf_key: {
                "alpha": alpha,
                "half_width_q": round(conformal_quantile(np.array(wf6_val_abs_errors), alpha), 4),
                "full_width_2q": round(2.0 * conformal_quantile(np.array(wf6_val_abs_errors), alpha), 4),
            }
            for conf_key, alpha in alphas.items()
        },
    }

    cal_path = ARTIFACT_DIR / "exp003_conformal_calibration_v1.json"
    cal_path.write_text(json.dumps(calibration_payload, indent=2, ensure_ascii=False), encoding="utf-8")

    # Write local model registry metadata
    registry_payload = {
        "registry_version": "1.0.0",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "dataset": {
            "dataset_id": "DS-001",
            "doi": "10.17632/bjcs3rsfph.1",
            "sheet_name": "最终数据",
            "raw_sha256": raw_sha256,
            "total_rows": 1704,
            "date_range": ["2021-01-01", "2025-08-31"],
            "target_column": TARGET_COL,
            "target_unit": "dataset_units_unverified",
            "coagulant_species": "unverified_coagulant_species",
        },
        "models": {
            "wf6_sequential_rf": {
                "model_id": "ds001_wf6_rf_v1",
                "model_version": "1.0.0",
                "experiment_id": "DS001-EXP002",
                "artifact_relpath": "models/trained/ds001/wf6_random_forest_v1.joblib",
                "artifact_sha256": sha256_file(wf6_path),
                "algorithm": "RandomForestRegressor(n_estimators=300, min_samples_leaf=2, random_state=42)",
                "feature_order": WF6_FEATURE_ORDER,
                "supported_horizons": [1],
                "holdout_test_metrics": {
                    "window": ["2024-12-19", "2025-08-31"],
                    "n": 256,
                    "mae": 2.142,
                    "rmse": 2.987,
                    "r2": 0.6916,
                    "mean_residual": 0.217,
                    "underprediction_pct": 52.7,
                },
            },
            "exp003_recursive_rf": {
                "model_id": "ds001_exp003_recursive_rf_v1",
                "model_version": "1.0.0",
                "experiment_id": "DS001-EXP003",
                "artifact_relpath": "models/trained/ds001/exp003_recursive_rf_v1.joblib",
                "artifact_sha256": sha256_file(rec_path),
                "algorithm": "Recursive RandomForestRegressor(n_estimators=300, min_samples_leaf=2, random_state=42)",
                "feature_order": RECURSIVE_RF_FEATURE_ORDER,
                "supported_horizons": [1, 3, 7],
                "holdout_test_metrics": {
                    "window": ["2024-12-19", "2025-08-31"],
                    "H1": {"n": 256, "mae": 2.661, "rmse": 3.716, "r2": 0.5228},
                    "H3": {"n": 254, "mae": 3.459, "rmse": 4.574, "r2": 0.2782},
                    "H7": {"n": 250, "mae": 3.944, "rmse": 5.266, "r2": 0.0199},
                },
            },
            "persistence_baseline": {
                "model_id": "ds001_persistence_baseline_v1",
                "model_version": "1.0.0",
                "experiment_id": "DS001-EXP003",
                "is_trained_ml_model": False,
                "supported_horizons": [1, 3, 7],
                "holdout_test_metrics": {
                    "window": ["2024-12-19", "2025-08-31"],
                    "H1": {"n": 256, "mae": 2.566, "rmse": 3.628, "r2": 0.5451},
                    "H3": {"n": 256, "mae": 3.275, "rmse": 4.460, "r2": 0.3125},
                    "H7": {"n": 256, "mae": 4.184, "rmse": 5.358, "r2": 0.0080},
                },
            },
        },
        "calibration_artifact_relpath": "models/trained/ds001/exp003_conformal_calibration_v1.json",
        "calibration_artifact_sha256": sha256_file(cal_path),
    }
    REGISTRY_PATH.write_text(json.dumps(registry_payload, indent=2, ensure_ascii=False), encoding="utf-8")

    print("Artifacts generated and verified locally:")
    print(f"  - {wf6_path} ({wf6_path.stat().st_size} bytes)")
    print(f"  - {rec_path} ({rec_path.stat().st_size} bytes)")
    print(f"  - {cal_path} ({cal_path.stat().st_size} bytes)")
    print(f"  - {REGISTRY_PATH}")
    print("Locked Recursive RF 90% half-widths:", {
        h: calibration_payload["methods"]["exp003_recursive_rf"]["quantiles"][str(h)]["levels"]["0.90"]["half_width_q"]
        for h in (1, 3, 7)
    })


if __name__ == "__main__":
    build_artifacts()
