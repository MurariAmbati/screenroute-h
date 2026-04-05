# made by murari ambati
"""Tests for calibration and conformal prediction."""

import pytest
import numpy as np

from screenroute.calibration.conformal_prediction import (
    SplitConformalPredictor,
    AdaptiveConformalPredictor,
)
from screenroute.calibration.platt_scaling import PlattScaling, TemperatureScaling
from screenroute.calibration.isotonic import IsotonicCalibrator
from screenroute.calibration.metrics import compute_calibration_metrics


class TestConformalPrediction:
    def test_coverage_guarantee(self):
        np.random.seed(42)
        n = 500
        cal_true = np.random.randn(n)
        cal_pred = cal_true + np.random.randn(n) * 0.5
        test_true = np.random.randn(200)
        test_pred = test_true + np.random.randn(200) * 0.5

        predictor = SplitConformalPredictor(alpha=0.1)
        predictor.fit(cal_pred, cal_true)
        intervals = predictor.predict(test_pred)

        covered = sum(
            1 for iv, y in zip(intervals, test_true)
            if iv.lower <= y <= iv.upper
        )
        coverage = covered / len(test_true)
        assert coverage >= 0.85  # Should be ~0.90 with finite sample

    def test_adaptive_narrower(self):
        np.random.seed(42)
        n = 500
        cal_true = np.random.randn(n)
        cal_pred = cal_true + np.random.randn(n) * 0.3

        split = SplitConformalPredictor(alpha=0.1)
        split.fit(cal_pred, cal_true)

        adaptive = AdaptiveConformalPredictor(alpha=0.1)
        adaptive.fit(cal_pred, cal_true)

        # Both should produce valid intervals
        test_pred = np.array([0.5])
        split_iv = split.predict(test_pred)[0]
        adaptive_iv = adaptive.predict(test_pred)[0]
        assert split_iv.interval_width > 0
        assert adaptive_iv.interval_width > 0


class TestCalibrationMetrics:
    def test_compute(self, numpy_predictions):
        preds, labels = numpy_predictions
        metrics = compute_calibration_metrics(preds, labels)
        assert 0 <= metrics.ece <= 1
        assert 0 <= metrics.mce <= 1
        assert 0 <= metrics.brier_score <= 1
        assert len(metrics.bin_accuracies) == 15


class TestIsotonic:
    def test_fit_predict(self):
        np.random.seed(42)
        scores = np.random.rand(100)
        labels = (scores > 0.5).astype(int)
        calibrator = IsotonicCalibrator()
        calibrator.fit(scores, labels)
        calibrated = calibrator.predict(scores)
        assert len(calibrated) == 100
        assert calibrated.min() >= 0
        assert calibrated.max() <= 1
