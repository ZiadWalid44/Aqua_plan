"""Conformal prediction interval engine for AquaPlan DS-001 forecasting.

Loads locked validation quantiles from local EXP003 artifacts without inventing values,
calculates symmetric prediction intervals, and enforces scientific/safety disclaimers.
Includes a disabled extension hook for future EXP004 Adaptive Conformal Inference.
"""

from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
from typing import Any


class CalibrationArtifactError(RuntimeError):
    """Raised when local calibration artifacts are missing, corrupted, or unsupported."""


@dataclass(frozen=True)
class ConformalIntervalResult:
    lower_bound: float
    upper_bound: float
    half_width_q: float
    full_width_2q: float
    confidence_level: float
    horizon_days: int
    method_key: str
    calibration_id: str
    calibration_policy: str
    calibration_window: dict[str, str]
    calibration_sample_size: int
    adaptive_conformal_enabled: bool
    disclaimers: list[str]


class ConformalUncertaintyService:
    """Loads locked EXP003 validation conformal quantiles from local storage."""

    SUPPORTED_CONFIDENCE_LEVELS = (0.80, 0.90, 0.95)
    SUPPORTED_HORIZONS = (1, 3, 7)

    def __init__(self, calibration_path: Path) -> None:
        self.calibration_path = Path(calibration_path)
        self._payload: dict[str, Any] | None = None

    def _load(self) -> dict[str, Any]:
        if self._payload is not None:
            return self._payload
        if not self.calibration_path.is_file():
            raise CalibrationArtifactError(
                "Local conformal calibration artifact is missing. Cannot compute calibrated uncertainty intervals."
            )
        try:
            data = json.loads(self.calibration_path.read_text(encoding="utf-8"))
        except Exception as exc:
            raise CalibrationArtifactError("Local conformal calibration artifact is unreadable or malformed.") from exc
        if not isinstance(data, dict) or "methods" not in data:
            raise CalibrationArtifactError("Local conformal calibration artifact failed schema verification.")
        self._payload = data
        return data

    @staticmethod
    def _format_confidence_key(confidence_level: float) -> str:
        rounded = round(float(confidence_level), 2)
        if rounded not in ConformalUncertaintyService.SUPPORTED_CONFIDENCE_LEVELS:
            raise ValueError(
                f"Unsupported confidence_level={confidence_level}. Supported levels: {ConformalUncertaintyService.SUPPORTED_CONFIDENCE_LEVELS}."
            )
        return f"{rounded:.2f}"

    def compute_interval(
        self,
        point_prediction: float,
        method_key: str,
        horizon_days: int,
        confidence_level: float = 0.90,
        use_adaptive_calibration: bool = False,
    ) -> ConformalIntervalResult:
        if use_adaptive_calibration:
            raise ValueError(
                "Adaptive Conformal Inference (EXP004) is disabled until separately validated. "
                "Only locked static full-validation calibration is permitted."
            )
        if horizon_days not in self.SUPPORTED_HORIZONS:
            raise ValueError(
                f"Unsupported horizon_days={horizon_days}. Supported horizons: {self.SUPPORTED_HORIZONS}."
            )
        conf_key = self._format_confidence_key(confidence_level)
        data = self._load()

        methods = data.get("methods", {})
        if method_key not in methods:
            raise ValueError(f"Unsupported forecasting method_key='{method_key}' for conformal calibration.")

        method_entry = methods[method_key]
        h_map = method_entry.get("quantiles", {}).get(str(horizon_days))
        if not h_map:
            raise CalibrationArtifactError(
                f"No verified calibration quantiles exist for method='{method_key}' at horizon H={horizon_days}."
            )

        level_entry = h_map.get("levels", {}).get(conf_key)
        if not level_entry or "half_width_q" not in level_entry:
            raise CalibrationArtifactError(
                f"No verified calibration quantile exists for method='{method_key}', H={horizon_days}, confidence={conf_key}."
            )

        half_width = float(level_entry["half_width_q"])
        full_width = float(level_entry.get("full_width_2q", round(2.0 * half_width, 4)))
        lower = float(point_prediction) - half_width
        upper = float(point_prediction) + half_width

        return ConformalIntervalResult(
            lower_bound=round(lower, 4),
            upper_bound=round(upper, 4),
            half_width_q=round(half_width, 4),
            full_width_2q=round(full_width, 4),
            confidence_level=round(float(confidence_level), 2),
            horizon_days=int(horizon_days),
            method_key=method_key,
            calibration_id=str(data.get("calibration_id", "DS001-EXP003-VAL-CONFORMAL-LOCKED-V1")),
            calibration_policy=str(data.get("calibration_policy", "LOCKED_STATIC_FULL_VALIDATION")),
            calibration_window=dict(data.get("calibration_window", {})),
            calibration_sample_size=int(h_map.get("calibration_n", 0)),
            adaptive_conformal_enabled=bool(data.get("adaptive_conformal_enabled", False)),
            disclaimers=list(data.get("scientific_disclaimers", [])),
        )

    def get_calibration_summary(self) -> dict[str, Any]:
        data = self._load()
        return {
            "calibration_id": data.get("calibration_id"),
            "calibration_policy": data.get("calibration_policy"),
            "adaptive_conformal_enabled": data.get("adaptive_conformal_enabled", False),
            "adaptive_conformal_status": data.get("adaptive_conformal_status", "DISABLED_PENDING_EXP004"),
            "calibration_window": data.get("calibration_window", {}),
            "methods": data.get("methods", {}),
            "scientific_disclaimers": data.get("scientific_disclaimers", []),
        }
