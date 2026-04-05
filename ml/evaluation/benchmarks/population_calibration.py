# made by murari ambati
"""Benchmark: Population-level calibration against registry data."""

from __future__ import annotations

import numpy as np
from dataclasses import dataclass

from screenroute.calibration.metrics import compute_calibration_metrics, CalibrationMetrics


@dataclass
class PopulationCalibrationResult:
    """Results from population calibration benchmark."""
    predicted_incidence: float        # Model-predicted incidence rate
    observed_incidence: float         # SEER/registry observed rate
    o_e_ratio: float                  # Observed/Expected ratio
    calibration: CalibrationMetrics
    subgroup_results: dict[str, float]


def benchmark_population_calibration(
    predictions: np.ndarray,
    outcomes: np.ndarray,
    registry_rate: float,
    subgroup_labels: dict[str, np.ndarray] | None = None,
) -> PopulationCalibrationResult:
    """Compare model predictions against population-level cancer incidence.

    Args:
        predictions: (N,) predicted risk probabilities.
        outcomes: (N,) binary cancer outcomes.
        registry_rate: Expected population incidence (e.g., from SEER).
        subgroup_labels: Optional dict mapping subgroup names to boolean masks.
    """
    predicted_incidence = float(predictions.mean())
    observed_incidence = float(outcomes.mean())
    o_e = observed_incidence / max(predicted_incidence, 1e-10)

    calibration = compute_calibration_metrics(predictions, outcomes)

    subgroup_results = {}
    if subgroup_labels is not None:
        for name, mask in subgroup_labels.items():
            sub_pred = predictions[mask].mean()
            sub_obs = outcomes[mask].mean()
            subgroup_results[name] = float(sub_obs / max(sub_pred, 1e-10))

    return PopulationCalibrationResult(
        predicted_incidence=predicted_incidence,
        observed_incidence=observed_incidence,
        o_e_ratio=o_e,
        calibration=calibration,
        subgroup_results=subgroup_results,
    )
