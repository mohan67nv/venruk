"""Confidence calibration — predicted vs actual model for P12 (L4)."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from venruk.product.feature_flags import is_product_enabled
from venruk.product.learning.models import (
    CALIBRATION_MODEL_VERSION,
    CalibrationModel,
    DEFAULT_CALIBRATION_MIN_SAMPLES,
    ValidationVerdict,
)
from venruk.product.learning.store import LearningRepository

_CALIBRATION_BINS: tuple[float, ...] = (0.0, 0.2, 0.4, 0.6, 0.8, 1.0)


@dataclass(frozen=True)
class CalibrationFitResult:
    model: CalibrationModel | None
    updated: bool
    reason: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "updated": self.updated,
            "reason": self.reason,
            "model": self.model.to_dict() if self.model else None,
        }


class ConfidenceCalibrator:
    """Fit calibration curves from prediction validation verdicts."""

    def __init__(
        self,
        project_root: Path | str,
        *,
        store: LearningRepository | None = None,
        min_samples: int = DEFAULT_CALIBRATION_MIN_SAMPLES,
    ) -> None:
        self._root = Path(project_root).resolve()
        self._store = store or LearningRepository(self._root)
        self._min_samples = min_samples

    def fit(
        self,
        verdicts: list[ValidationVerdict],
        *,
        organization: str,
        strategy_class: str = "execution",
    ) -> CalibrationFitResult:
        """Fit or retain previous model when sample_n < min_samples (§18)."""
        if not is_product_enabled("product.learning.calibration"):
            return CalibrationFitResult(
                model=self._store.get_active_calibration(organization, strategy_class),
                updated=False,
                reason="calibration_flag_disabled",
            )

        pred_verdicts = [
            v
            for v in verdicts
            if v.target_kind == "prediction" and v.organization == organization
        ]
        if len(pred_verdicts) < self._min_samples:
            previous = self._store.get_active_calibration(organization, strategy_class)
            return CalibrationFitResult(
                model=previous,
                updated=False,
                reason="insufficient_samples",
            )

        predicted = [v.confidence_predicted for v in pred_verdicts]
        actual = [v.confidence_actual for v in pred_verdicts]
        mean_pred = sum(predicted) / len(predicted)
        mean_actual = sum(actual) / len(actual)
        brier = sum((p - a) ** 2 for p, a in zip(predicted, actual)) / len(predicted)
        reliability = max(0.0, 1.0 - brier)
        if mean_pred > 0:
            factor = mean_actual / mean_pred
        else:
            factor = reliability
        factor = max(0.3, min(1.0, factor))

        curve_points = _curve_points(pred_verdicts)
        previous = self._store.get_active_calibration(organization, strategy_class)
        if previous is not None:
            self._store.append_calibration(
                CalibrationModel(
                    model_version=previous.model_version,
                    strategy_class=previous.strategy_class,
                    organization=previous.organization,
                    sample_n=previous.sample_n,
                    curve_points=previous.curve_points,
                    reliability_score=previous.reliability_score,
                    calibration_factor=previous.calibration_factor,
                    fitted_at=previous.fitted_at,
                    status="superseded",
                )
            )

        model = CalibrationModel.build(
            organization=organization,
            strategy_class=strategy_class,
            sample_n=len(pred_verdicts),
            curve_points=tuple(curve_points),
            reliability_score=reliability,
            calibration_factor=factor,
            status="active",
        )
        self._store.append_calibration(model)
        self._store.emit_event(
            "learning.calibration.updated",
            {
                "model_version": model.model_version,
                "strategy_class": strategy_class,
                "sample_n": model.sample_n,
                "calibration_factor": model.calibration_factor,
                "reliability_score": model.reliability_score,
            },
        )
        return CalibrationFitResult(model=model, updated=True)

    def active_model(
        self,
        organization: str = "default",
        strategy_class: str = "execution",
    ) -> CalibrationModel | None:
        return self._store.get_active_calibration(organization, strategy_class)

    def active_factor(
        self,
        organization: str = "default",
        strategy_class: str = "execution",
    ) -> float:
        if not is_product_enabled("product.learning.calibration"):
            return 1.0
        model = self.active_model(organization, strategy_class)
        return model.calibration_factor if model is not None else 1.0


def resolve_calibration_factor(
    project_root: Path | str,
    *,
    organization: str = "default",
    strategy_class: str = "execution",
) -> float:
    """P12 soft dep seam — returns 1.0 when calibration flag is OFF."""
    return ConfidenceCalibrator(project_root).active_factor(
        organization, strategy_class=strategy_class
    )


def _curve_points(verdicts: list[ValidationVerdict]) -> list[dict[str, Any]]:
    points: list[dict[str, Any]] = []
    for low, high in zip(_CALIBRATION_BINS, _CALIBRATION_BINS[1:]):
        bucket = [v for v in verdicts if low <= v.confidence_predicted < high]
        if not bucket:
            continue
        points.append(
            {
                "bin": f"{low:.1f}-{high:.1f}",
                "predicted_mean": round(
                    sum(v.confidence_predicted for v in bucket) / len(bucket), 4
                ),
                "actual_mean": round(
                    sum(v.confidence_actual for v in bucket) / len(bucket), 4
                ),
                "count": len(bucket),
            }
        )
    return points
