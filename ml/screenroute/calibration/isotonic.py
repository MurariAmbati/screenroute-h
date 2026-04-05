# made by murari ambati
"""Isotonic regression for non-parametric probability calibration."""

from __future__ import annotations

import numpy as np


class IsotonicCalibrator:
    """Isotonic regression calibrator.

    Non-parametric, monotone calibration method that fits a
    step function to map model scores to calibrated probabilities.
    More flexible than Platt scaling but requires more calibration data.
    """

    def __init__(self):
        self._x: np.ndarray | None = None
        self._y: np.ndarray | None = None
        self._fitted = False

    def fit(self, scores: np.ndarray, labels: np.ndarray) -> None:
        """Fit isotonic regression on calibration data."""
        try:
            from sklearn.isotonic import IsotonicRegression
            self._model = IsotonicRegression(
                y_min=0.0, y_max=1.0, out_of_bounds="clip"
            )
            self._model.fit(scores, labels)
            self._fitted = True
        except ImportError:
            # Fallback: manual PAVA implementation
            self._fit_pava(scores, labels)

    def predict(self, scores: np.ndarray) -> np.ndarray:
        """Calibrate scores using fitted isotonic regression."""
        if not self._fitted:
            raise RuntimeError("Must call fit() before predict().")

        if hasattr(self, "_model"):
            return self._model.predict(scores)

        return self._predict_pava(scores)

    def _fit_pava(self, scores: np.ndarray, labels: np.ndarray) -> None:
        """Pool Adjacent Violators Algorithm (PAVA) implementation."""
        order = np.argsort(scores)
        scores_sorted = scores[order]
        labels_sorted = labels[order].astype(float)

        # PAVA
        n = len(labels_sorted)
        blocks = [[i] for i in range(n)]
        block_values = list(labels_sorted)

        i = 0
        while i < len(blocks) - 1:
            if block_values[i] > block_values[i + 1]:
                # Merge blocks
                merged_indices = blocks[i] + blocks[i + 1]
                merged_value = np.mean(labels_sorted[merged_indices])
                blocks[i] = merged_indices
                block_values[i] = merged_value
                blocks.pop(i + 1)
                block_values.pop(i + 1)
                if i > 0:
                    i -= 1
            else:
                i += 1

        # Store fitted values
        self._x = np.array([scores_sorted[b[0]] for b in blocks])
        self._y = np.array(block_values)
        self._fitted = True

    def _predict_pava(self, scores: np.ndarray) -> np.ndarray:
        """Predict using PAVA-fitted isotonic regression."""
        indices = np.searchsorted(self._x, scores, side="right") - 1
        indices = np.clip(indices, 0, len(self._y) - 1)
        return self._y[indices]
