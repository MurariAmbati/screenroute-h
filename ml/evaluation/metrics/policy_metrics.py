# made by murari ambati
"""Policy-specific evaluation: screening efficiency, harm avoidance."""

from __future__ import annotations

import numpy as np
from dataclasses import dataclass


@dataclass
class PolicyMetrics:
    """Policy performance evaluation."""
    mean_lifetime_screens: float
    mean_cancers_detected: float
    mean_interval_cancers: float
    mean_false_positives: float
    mean_overdiagnoses: float
    radiation_exposure_msv: float
    quality_adjusted_life_years: float
    cost_effectiveness_ratio: float


def evaluate_policy(
    screening_decisions: np.ndarray,     # (N, T) binary: screen or not
    cancer_outcomes: np.ndarray,          # (N, T) binary
    interval_cancers: np.ndarray,         # (N, T) binary
    false_positives: np.ndarray,          # (N, T) binary
    radiation_per_screen: float = 0.4,    # mSv per mammogram
    screening_cost: float = 200.0,        # USD per screen
    cancer_treatment_cost: float = 50000.0,
) -> PolicyMetrics:
    """Evaluate screening policy across a simulated cohort."""
    n_patients = len(screening_decisions)

    total_screens = screening_decisions.sum(axis=1)
    detected = (screening_decisions & cancer_outcomes).sum(axis=1)
    ic = interval_cancers.sum(axis=1)
    fp = false_positives.sum(axis=1)

    # QALY estimation (simplified)
    base_qaly = 30.0  # Average remaining QALYs at screening age
    qaly_loss_fp = 0.01  # Per false positive
    qaly_gain_detection = 5.0  # Per early detection vs late
    mean_qaly = base_qaly + detected.mean() * qaly_gain_detection - fp.mean() * qaly_loss_fp

    total_cost = (
        total_screens.mean() * screening_cost
        + detected.mean() * cancer_treatment_cost * 0.5  # Early detection saves 50%
        + ic.mean() * cancer_treatment_cost
    )

    return PolicyMetrics(
        mean_lifetime_screens=float(total_screens.mean()),
        mean_cancers_detected=float(detected.mean()),
        mean_interval_cancers=float(ic.mean()),
        mean_false_positives=float(fp.mean()),
        mean_overdiagnoses=0.0,  # Requires counterfactual estimation
        radiation_exposure_msv=float(total_screens.mean() * radiation_per_screen),
        quality_adjusted_life_years=float(mean_qaly),
        cost_effectiveness_ratio=float(total_cost / max(mean_qaly, 1)),
    )
