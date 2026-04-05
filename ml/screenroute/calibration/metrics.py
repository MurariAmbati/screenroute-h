# made by murari ambati
"""Calibration metrics: ECE, MCE, reliability diagrams."""

from __future__ import annotations

import numpy as np
from dataclasses import dataclass


@dataclass
class CalibrationMetrics:
    """Calibration evaluation results."""
    ece: float                          # Expected Calibration Error
    mce: float                          # Maximum Calibration Error
    brier_score: float                  # Brier score
    bin_accuracies: list[float]         # Per-bin actual frequencies
    bin_confidences: list[float]        # Per-bin mean predicted probabilities
    bin_counts: list[int]              # Per-bin sample counts


def compute_calibration_metrics(
    predictions: np.ndarray,
    labels: np.ndarray,
    num_bins: int = 15,
) -> CalibrationMetrics:
    """Compute comprehensive calibration metrics.

    Args:
        predictions: (N,) predicted probabilities in [0, 1].
        labels: (N,) binary true labels.
        num_bins: Number of bins for ECE computation.
    """
    bin_boundaries = np.linspace(0, 1, num_bins + 1)
    bin_accuracies = []
    bin_confidences = []
    bin_counts = []

    for i in range(num_bins):
        in_bin = (predictions >= bin_boundaries[i]) & (predictions < bin_boundaries[i + 1])
        bin_size = in_bin.sum()
        bin_counts.append(int(bin_size))

        if bin_size > 0:
            bin_acc = labels[in_bin].mean()
            bin_conf = predictions[in_bin].mean()
            bin_accuracies.append(float(bin_acc))
            bin_confidences.append(float(bin_conf))
        else:
            bin_accuracies.append(0.0)
            bin_confidences.append(0.0)

    # ECE: weighted average of bin calibration errors
    total = sum(bin_counts)
    ece = sum(
        (count / max(total, 1)) * abs(acc - conf)
        for count, acc, conf in zip(bin_counts, bin_accuracies, bin_confidences)
    )

    # MCE: maximum bin calibration error
    mce = max(
        abs(acc - conf)
        for acc, conf in zip(bin_accuracies, bin_confidences)
    ) if bin_accuracies else 0.0

    # Brier score
    brier = float(np.mean((predictions - labels) ** 2))

    return CalibrationMetrics(
        ece=ece,
        mce=mce,
        brier_score=brier,
        bin_accuracies=bin_accuracies,
        bin_confidences=bin_confidences,
        bin_counts=bin_counts,
    )
