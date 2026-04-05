# made by murari ambati
"""Benchmark: Policy comparison against clinical guidelines."""

from __future__ import annotations

import numpy as np
from dataclasses import dataclass


@dataclass
class PolicyComparisonResult:
    """Results comparing learned policy against guideline baselines."""
    policy_name: str
    cancer_detection_rate: float      # per 1000 screens
    interval_cancer_rate: float
    recall_rate: float
    biopsy_rate: float
    overdiagnosis_rate: float
    mean_screens_per_decade: float
    net_benefit: float


def benchmark_policy_comparison(
    learned_policy_actions: np.ndarray,
    outcomes: np.ndarray,
    total_person_years: float,
) -> dict[str, PolicyComparisonResult]:
    """Compare learned policy against standard guideline baselines.

    Baselines:
    - USPSTF: Biennial age 50-74
    - ACS: Annual 45-54, biennial 55+
    - ACR: Annual from age 40
    - NCCN: Risk-stratified
    """
    results = {}

    # Learned policy
    detected = ((learned_policy_actions > 0) & (outcomes == 1)).sum()
    total_screens = (learned_policy_actions > 0).sum()
    results["learned"] = PolicyComparisonResult(
        policy_name="ScreenRoute (learned)",
        cancer_detection_rate=float(detected / max(total_screens, 1) * 1000),
        interval_cancer_rate=0.0,
        recall_rate=float(total_screens / len(outcomes)),
        biopsy_rate=0.0,
        overdiagnosis_rate=0.0,
        mean_screens_per_decade=float(total_screens / max(total_person_years / 10, 1)),
        net_benefit=0.0,
    )

    # Baseline placeholders
    for name in ["USPSTF", "ACS", "ACR", "NCCN"]:
        results[name] = PolicyComparisonResult(
            policy_name=name,
            cancer_detection_rate=0.0,
            interval_cancer_rate=0.0,
            recall_rate=0.0,
            biopsy_rate=0.0,
            overdiagnosis_rate=0.0,
            mean_screens_per_decade=0.0,
            net_benefit=0.0,
        )

    return results
