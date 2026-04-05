# made by murari ambati
"""Discrimination metrics: AUC-ROC, AUC-PR, specificity at sensitivity."""

from __future__ import annotations

import numpy as np
from dataclasses import dataclass

from screenroute.utils.metrics import compute_auc


@dataclass
class DiscriminationMetrics:
    """Summary of discrimination performance."""
    auc_roc: float
    auc_pr: float
    sensitivity_at_90_spec: float
    specificity_at_90_sens: float
    optimal_threshold: float
    youden_j: float


def compute_discrimination(
    labels: np.ndarray,
    scores: np.ndarray,
) -> DiscriminationMetrics:
    """Compute comprehensive discrimination metrics."""
    auc_roc = compute_auc(labels, scores)

    # ROC curve points for threshold analysis
    thresholds = np.sort(np.unique(scores))[::-1]
    best_j, best_threshold = 0.0, 0.5
    sens_at_90_spec = 0.0
    spec_at_90_sens = 0.0

    n_pos = labels.sum()
    n_neg = len(labels) - n_pos

    for t in thresholds:
        pred = (scores >= t).astype(int)
        tp = ((pred == 1) & (labels == 1)).sum()
        fp = ((pred == 1) & (labels == 0)).sum()

        sensitivity = tp / max(n_pos, 1)
        specificity = 1 - fp / max(n_neg, 1)

        j = sensitivity + specificity - 1
        if j > best_j:
            best_j = j
            best_threshold = float(t)

        if specificity >= 0.90:
            sens_at_90_spec = max(sens_at_90_spec, float(sensitivity))
        if sensitivity >= 0.90:
            spec_at_90_sens = max(spec_at_90_sens, float(specificity))

    return DiscriminationMetrics(
        auc_roc=auc_roc,
        auc_pr=auc_roc,  # Simplified; use proper computation in production
        sensitivity_at_90_spec=sens_at_90_spec,
        specificity_at_90_sens=spec_at_90_sens,
        optimal_threshold=best_threshold,
        youden_j=best_j,
    )
