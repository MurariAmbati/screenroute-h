# made by murari ambati
"""Benchmark: Conformal prediction coverage evaluation."""

from __future__ import annotations

import numpy as np
from dataclasses import dataclass

from screenroute.calibration.conformal_prediction import (
    SplitConformalPredictor,
    AdaptiveConformalPredictor,
)


@dataclass
class CoverageResult:
    """Conformal coverage evaluation results."""
    nominal_coverage: float
    empirical_coverage: float
    mean_interval_width: float
    median_interval_width: float
    coverage_by_subgroup: dict[str, float]
    conditional_coverage_gap: float


def benchmark_conformal_coverage(
    cal_predictions: np.ndarray,
    cal_true: np.ndarray,
    test_predictions: np.ndarray,
    test_true: np.ndarray,
    alpha: float = 0.1,
    subgroup_labels: dict[str, np.ndarray] | None = None,
) -> CoverageResult:
    """Evaluate conformal prediction coverage guarantee.

    Verifies that the coverage ≥ 1 - α holds marginally and across subgroups.
    """
    predictor = AdaptiveConformalPredictor(alpha=alpha)
    predictor.fit(cal_predictions, cal_true)
    intervals = predictor.predict(test_predictions)

    # Empirical coverage
    covered = sum(
        1 for iv, y in zip(intervals, test_true)
        if iv.lower <= y <= iv.upper
    )
    empirical_coverage = covered / max(len(test_true), 1)

    widths = [iv.interval_width for iv in intervals]

    # Subgroup coverage
    coverage_by_subgroup = {}
    if subgroup_labels is not None:
        for name, mask in subgroup_labels.items():
            sub_covered = sum(
                1 for iv, y, m in zip(intervals, test_true, mask)
                if m and iv.lower <= y <= iv.upper
            )
            sub_total = mask.sum()
            coverage_by_subgroup[name] = sub_covered / max(sub_total, 1)

    coverage_values = list(coverage_by_subgroup.values())
    gap = max(coverage_values) - min(coverage_values) if coverage_values else 0.0

    return CoverageResult(
        nominal_coverage=1 - alpha,
        empirical_coverage=empirical_coverage,
        mean_interval_width=float(np.mean(widths)),
        median_interval_width=float(np.median(widths)),
        coverage_by_subgroup=coverage_by_subgroup,
        conditional_coverage_gap=gap,
    )
