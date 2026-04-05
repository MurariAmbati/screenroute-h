# made by murari ambati
"""Conformal prediction for distribution-free uncertainty quantification.

Produces prediction intervals with guaranteed coverage using split conformal
prediction and its adaptive variants.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import torch


@dataclass
class ConformalInterval:
    """A conformal prediction interval with coverage guarantee."""
    lower: float
    upper: float
    point_estimate: float
    coverage_level: float
    interval_width: float


class SplitConformalPredictor:
    """Split conformal prediction for risk estimates.

    Guarantees marginal coverage P(Y ∈ C(X)) ≥ 1 - α without any
    distributional assumptions on the data.

    Usage:
    1. Fit on calibration set (held-out from training)
    2. Predict with guaranteed coverage on new data
    """

    def __init__(self, alpha: float = 0.1):
        """
        Args:
            alpha: Miscoverage rate. Coverage = 1 - alpha (e.g., 0.1 → 90% coverage).
        """
        self.alpha = alpha
        self.calibration_scores: np.ndarray | None = None
        self.quantile: float | None = None

    def fit(
        self,
        calibration_predictions: np.ndarray,
        calibration_true: np.ndarray,
    ) -> None:
        """Compute nonconformity scores on calibration data.

        Args:
            calibration_predictions: (N,) model predictions.
            calibration_true: (N,) true values.
        """
        scores = np.abs(calibration_predictions - calibration_true)
        self.calibration_scores = np.sort(scores)

        # Compute the conformal quantile
        n = len(scores)
        quantile_idx = int(np.ceil((1 - self.alpha) * (n + 1))) - 1
        quantile_idx = min(quantile_idx, n - 1)
        self.quantile = float(self.calibration_scores[quantile_idx])

    def predict(self, point_predictions: np.ndarray) -> list[ConformalInterval]:
        """Generate prediction intervals with coverage guarantee.

        Args:
            point_predictions: (N,) model predictions for new data.

        Returns:
            List of ConformalInterval objects.
        """
        if self.quantile is None:
            raise RuntimeError("Must call fit() before predict().")

        intervals = []
        for pred in point_predictions:
            intervals.append(ConformalInterval(
                lower=float(pred - self.quantile),
                upper=float(pred + self.quantile),
                point_estimate=float(pred),
                coverage_level=1 - self.alpha,
                interval_width=2 * self.quantile,
            ))
        return intervals


class AdaptiveConformalPredictor(SplitConformalPredictor):
    """Adaptive conformal prediction with locally-weighted intervals.

    Produces narrower intervals in regions where the model is more
    accurate and wider intervals where it's less certain. Uses the
    Mondrian conformal approach for conditional coverage.
    """

    def __init__(self, alpha: float = 0.1, num_bins: int = 10):
        super().__init__(alpha=alpha)
        self.num_bins = num_bins
        self.bin_quantiles: list[float] = []
        self.bin_edges: np.ndarray | None = None

    def fit(
        self,
        calibration_predictions: np.ndarray,
        calibration_true: np.ndarray,
    ) -> None:
        """Fit with binned calibration for adaptive intervals."""
        super().fit(calibration_predictions, calibration_true)

        scores = np.abs(calibration_predictions - calibration_true)

        # Bin by predicted risk level for conditional coverage
        self.bin_edges = np.quantile(
            calibration_predictions,
            np.linspace(0, 1, self.num_bins + 1),
        )
        self.bin_quantiles = []

        for i in range(self.num_bins):
            mask = (calibration_predictions >= self.bin_edges[i]) & \
                   (calibration_predictions < self.bin_edges[i + 1])
            if mask.sum() > 0:
                bin_scores = scores[mask]
                n = len(bin_scores)
                q_idx = min(int(np.ceil((1 - self.alpha) * (n + 1))) - 1, n - 1)
                self.bin_quantiles.append(float(np.sort(bin_scores)[q_idx]))
            else:
                self.bin_quantiles.append(self.quantile or 0.0)

    def predict(self, point_predictions: np.ndarray) -> list[ConformalInterval]:
        """Generate adaptive prediction intervals."""
        if not self.bin_quantiles:
            return super().predict(point_predictions)

        intervals = []
        for pred in point_predictions:
            bin_idx = np.searchsorted(self.bin_edges[1:], pred)
            bin_idx = min(bin_idx, len(self.bin_quantiles) - 1)
            q = self.bin_quantiles[bin_idx]

            intervals.append(ConformalInterval(
                lower=float(pred - q),
                upper=float(pred + q),
                point_estimate=float(pred),
                coverage_level=1 - self.alpha,
                interval_width=2 * q,
            ))
        return intervals
