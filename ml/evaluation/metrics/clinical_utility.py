# made by murari ambati
"""Clinical utility metrics: NNS, NNT, decision curve analysis."""

from __future__ import annotations

import numpy as np
from dataclasses import dataclass

from screenroute.utils.metrics import compute_net_benefit


@dataclass
class ClinicalUtilityMetrics:
    """Clinical utility evaluation results."""
    number_needed_to_screen: float    # NNS: screens per cancer detected
    number_needed_to_biopsy: float    # Biopsies per cancer found
    net_benefit_at_threshold: dict[str, float]
    decision_curve: list[tuple[float, float]]


def compute_clinical_utility(
    labels: np.ndarray,
    scores: np.ndarray,
    total_screens: int,
    biopsies: int,
    biopsies_positive: int,
) -> ClinicalUtilityMetrics:
    """Compute clinical utility metrics."""
    cancers_detected = ((scores >= 0.5) & (labels == 1)).sum()
    nns = total_screens / max(cancers_detected, 1)
    nnb = biopsies / max(biopsies_positive, 1)

    # Decision curve at multiple thresholds
    thresholds = [0.01, 0.02, 0.05, 0.1, 0.2, 0.5]
    nb_dict = {}
    curve = []
    for t in thresholds:
        nb = compute_net_benefit(labels, scores, t)
        nb_dict[f"threshold_{t}"] = nb
        curve.append((t, nb))

    return ClinicalUtilityMetrics(
        number_needed_to_screen=float(nns),
        number_needed_to_biopsy=float(nnb),
        net_benefit_at_threshold=nb_dict,
        decision_curve=curve,
    )
