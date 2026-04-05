# made by murari ambati
"""Evaluation metrics for screening policy assessment."""

from __future__ import annotations

import numpy as np
from dataclasses import dataclass


@dataclass
class ScreeningMetrics:
    """Comprehensive screening evaluation metrics."""
    # Detection
    sensitivity: float
    specificity: float
    ppv: float
    npv: float
    auc_roc: float
    auc_pr: float

    # Screening-specific
    cancer_detection_rate: float      # per 1000 screens
    recall_rate: float                # proportion recalled
    interval_cancer_rate: float       # cancers between screens
    biopsy_yield: float               # fraction of biopsies that are malignant

    # Harm metrics
    false_positive_rate: float
    overdiagnosis_rate: float
    mean_screens_per_year: float
    cumulative_radiation: float       # mSv


def compute_auc(labels: np.ndarray, scores: np.ndarray) -> float:
    """Compute AUC-ROC using the trapezoidal rule."""
    order = np.argsort(-scores)
    labels = labels[order]

    n_pos = labels.sum()
    n_neg = len(labels) - n_pos
    if n_pos == 0 or n_neg == 0:
        return 0.5

    tpr_prev, fpr_prev = 0.0, 0.0
    auc = 0.0
    tp, fp = 0, 0

    for label in labels:
        if label == 1:
            tp += 1
        else:
            fp += 1
        tpr = tp / n_pos
        fpr = fp / n_neg
        auc += (fpr - fpr_prev) * (tpr + tpr_prev) / 2
        tpr_prev, fpr_prev = tpr, fpr

    return float(auc)


def compute_screening_metrics(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    y_scores: np.ndarray,
    total_screens: int,
    interval_cancers: int = 0,
    biopsies_performed: int = 0,
    biopsies_malignant: int = 0,
    overdiagnosed: int = 0,
    mean_screens: float = 1.0,
    cumulative_radiation_msv: float = 0.0,
) -> ScreeningMetrics:
    """Compute comprehensive screening evaluation metrics."""
    tp = ((y_true == 1) & (y_pred == 1)).sum()
    tn = ((y_true == 0) & (y_pred == 0)).sum()
    fp = ((y_true == 0) & (y_pred == 1)).sum()
    fn = ((y_true == 1) & (y_pred == 0)).sum()

    sensitivity = tp / max(tp + fn, 1)
    specificity = tn / max(tn + fp, 1)
    ppv = tp / max(tp + fp, 1)
    npv = tn / max(tn + fn, 1)

    return ScreeningMetrics(
        sensitivity=float(sensitivity),
        specificity=float(specificity),
        ppv=float(ppv),
        npv=float(npv),
        auc_roc=compute_auc(y_true, y_scores),
        auc_pr=compute_auc(y_true, y_scores),  # Simplified; use proper PR-AUC
        cancer_detection_rate=float(tp / max(total_screens, 1) * 1000),
        recall_rate=float((tp + fp) / max(total_screens, 1)),
        interval_cancer_rate=float(interval_cancers / max(total_screens, 1) * 1000),
        biopsy_yield=float(biopsies_malignant / max(biopsies_performed, 1)),
        false_positive_rate=float(fp / max(fp + tn, 1)),
        overdiagnosis_rate=float(overdiagnosed / max(tp, 1)),
        mean_screens_per_year=mean_screens,
        cumulative_radiation=cumulative_radiation_msv,
    )


def compute_net_benefit(
    y_true: np.ndarray,
    y_scores: np.ndarray,
    threshold: float,
) -> float:
    """Decision curve analysis: net benefit at a given threshold.

    NB = (TP/N) - (FP/N) × (threshold / (1 - threshold))
    """
    y_pred = (y_scores >= threshold).astype(int)
    n = len(y_true)
    tp = ((y_true == 1) & (y_pred == 1)).sum()
    fp = ((y_true == 0) & (y_pred == 1)).sum()

    return float(tp / n - fp / n * (threshold / (1 - threshold)))
