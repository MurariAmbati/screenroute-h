# made by murari ambati
"""Benchmark: Benefit-harm frontier evaluation."""

from __future__ import annotations

import numpy as np
from dataclasses import dataclass

from screenroute.policy.benefit_harm import BenefitHarmAnalyzer, BenefitHarmProfile


@dataclass
class FrontierResult:
    """Benefit-harm Pareto frontier analysis results."""
    pareto_profiles: list[BenefitHarmProfile]
    num_policies_evaluated: int
    dominated_fraction: float
    hypervolume: float


def benchmark_benefit_harm_frontier(
    policy_profiles: list[BenefitHarmProfile],
) -> FrontierResult:
    """Evaluate the Pareto frontier of benefit-harm trade-offs.

    Identifies non-dominated policies across the benefit-harm space.
    """
    analyzer = BenefitHarmAnalyzer()
    n_total = len(policy_profiles)

    # Find non-dominated (Pareto-optimal) profiles
    pareto = []
    for i, profile_i in enumerate(policy_profiles):
        dominated = False
        for j, profile_j in enumerate(policy_profiles):
            if i != j and analyzer.dominates(profile_j, profile_i):
                dominated = True
                break
        if not dominated:
            pareto.append(profile_i)

    # Hypervolume indicator (2D: benefit vs harm)
    ref_point = (0.0, 1.0)  # worst possible (0 benefit, max harm)
    pareto_sorted = sorted(pareto, key=lambda p: p.total_benefit)

    hypervolume = 0.0
    prev_harm = ref_point[1]
    for p in pareto_sorted:
        width = p.total_benefit
        height = max(prev_harm - p.total_harm, 0)
        hypervolume += width * height
        prev_harm = min(prev_harm, p.total_harm)

    dominated_fraction = 1 - len(pareto) / max(n_total, 1)

    return FrontierResult(
        pareto_profiles=pareto,
        num_policies_evaluated=n_total,
        dominated_fraction=dominated_fraction,
        hypervolume=hypervolume,
    )
