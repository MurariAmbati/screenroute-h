# made by murari ambati
"""Benchmark: Subgroup equity analysis across demographics."""

from __future__ import annotations

import numpy as np
from dataclasses import dataclass

from screenroute.utils.metrics import compute_auc


@dataclass
class EquityMetrics:
    """Equity evaluation across demographic subgroups."""
    subgroup_aucs: dict[str, float]
    auc_gap: float                    # Max - Min AUC across subgroups
    subgroup_fprs: dict[str, float]
    fpr_gap: float
    subgroup_tprs: dict[str, float]
    tpr_gap: float
    equalized_odds_gap: float


def benchmark_equity(
    predictions: np.ndarray,
    labels: np.ndarray,
    subgroup_col: np.ndarray,
    subgroup_names: dict[int, str],
    threshold: float = 0.5,
) -> EquityMetrics:
    """Evaluate model fairness across demographic subgroups.

    Computes AUC, TPR, and FPR gaps to identify disparate performance.
    """
    subgroup_aucs = {}
    subgroup_fprs = {}
    subgroup_tprs = {}

    for code, name in subgroup_names.items():
        mask = subgroup_col == code
        if mask.sum() < 10:
            continue

        sub_pred = predictions[mask]
        sub_labels = labels[mask]
        sub_binary = (sub_pred >= threshold).astype(int)

        # AUC
        subgroup_aucs[name] = compute_auc(sub_labels, sub_pred)

        # TPR (sensitivity)
        pos_mask = sub_labels == 1
        if pos_mask.sum() > 0:
            subgroup_tprs[name] = float((sub_binary[pos_mask] == 1).mean())
        else:
            subgroup_tprs[name] = 0.0

        # FPR
        neg_mask = sub_labels == 0
        if neg_mask.sum() > 0:
            subgroup_fprs[name] = float((sub_binary[neg_mask] == 1).mean())
        else:
            subgroup_fprs[name] = 0.0

    auc_values = list(subgroup_aucs.values())
    fpr_values = list(subgroup_fprs.values())
    tpr_values = list(subgroup_tprs.values())

    return EquityMetrics(
        subgroup_aucs=subgroup_aucs,
        auc_gap=max(auc_values) - min(auc_values) if auc_values else 0.0,
        subgroup_fprs=subgroup_fprs,
        fpr_gap=max(fpr_values) - min(fpr_values) if fpr_values else 0.0,
        subgroup_tprs=subgroup_tprs,
        tpr_gap=max(tpr_values) - min(tpr_values) if tpr_values else 0.0,
        equalized_odds_gap=(
            (max(tpr_values) - min(tpr_values) + max(fpr_values) - min(fpr_values)) / 2
            if tpr_values and fpr_values else 0.0
        ),
    )
