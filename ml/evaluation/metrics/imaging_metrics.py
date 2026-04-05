# made by murari ambati
"""Imaging-specific evaluation: detection, density classification."""

from __future__ import annotations

import numpy as np
from dataclasses import dataclass


@dataclass
class ImagingMetrics:
    """Imaging model evaluation results."""
    density_accuracy: float
    density_kappa: float              # Quadratic weighted kappa
    detection_sensitivity: float
    detection_fp_per_image: float
    birads_accuracy: float
    birads_kappa: float


def compute_quadratic_weighted_kappa(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    num_classes: int = 4,
) -> float:
    """Compute quadratic weighted Cohen's kappa for ordinal classification."""
    confusion = np.zeros((num_classes, num_classes))
    for t, p in zip(y_true, y_pred):
        confusion[int(t), int(p)] += 1

    n = confusion.sum()
    row_sum = confusion.sum(axis=1)
    col_sum = confusion.sum(axis=0)
    expected = np.outer(row_sum, col_sum) / max(n, 1)

    weights = np.zeros((num_classes, num_classes))
    for i in range(num_classes):
        for j in range(num_classes):
            weights[i, j] = (i - j) ** 2 / (num_classes - 1) ** 2

    observed = (weights * confusion).sum() / max(n, 1)
    expected_w = (weights * expected).sum() / max(n, 1)

    return float(1 - observed / max(expected_w, 1e-10))


def evaluate_imaging(
    density_true: np.ndarray,
    density_pred: np.ndarray,
    birads_true: np.ndarray,
    birads_pred: np.ndarray,
    detection_tp: int = 0,
    detection_fp: int = 0,
    detection_fn: int = 0,
    num_images: int = 1,
) -> ImagingMetrics:
    """Evaluate imaging model performance."""
    return ImagingMetrics(
        density_accuracy=float((density_true == density_pred).mean()),
        density_kappa=compute_quadratic_weighted_kappa(density_true, density_pred, 4),
        detection_sensitivity=float(detection_tp / max(detection_tp + detection_fn, 1)),
        detection_fp_per_image=float(detection_fp / max(num_images, 1)),
        birads_accuracy=float((birads_true == birads_pred).mean()),
        birads_kappa=compute_quadratic_weighted_kappa(birads_true, birads_pred, 7),
    )
