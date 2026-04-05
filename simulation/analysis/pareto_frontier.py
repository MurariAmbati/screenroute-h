# made by murari ambati
"""Pareto frontier analysis for benefit-harm trade-offs.

Identifies the Pareto-optimal set of screening strategies that offer
the best trade-offs between detection benefit and screening harm.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import numpy as np


@dataclass
class PolicyPoint:
    """A single policy evaluated on the benefit-harm plane."""
    name: str
    benefit: float                     # e.g., cancer detection rate
    harm: float                        # e.g., false positive rate
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class ParetoFrontier:
    """The Pareto frontier of non-dominated screening policies."""
    frontier_points: list[PolicyPoint]
    dominated_points: list[PolicyPoint]
    hypervolume: float
    num_evaluated: int


def find_pareto_frontier(
    policies: list[PolicyPoint],
    maximize_benefit: bool = True,
    minimize_harm: bool = True,
) -> ParetoFrontier:
    """Find the Pareto-optimal frontier from evaluated policies.

    A policy P dominates Q if P has higher benefit and lower harm
    (or equal in one and strictly better in the other).
    """
    frontier = []
    dominated = []

    for i, p_i in enumerate(policies):
        is_dominated = False
        for j, p_j in enumerate(policies):
            if i == j:
                continue
            b_better = (p_j.benefit >= p_i.benefit) if maximize_benefit else (p_j.benefit <= p_i.benefit)
            h_better = (p_j.harm <= p_i.harm) if minimize_harm else (p_j.harm >= p_i.harm)
            b_strict = (p_j.benefit > p_i.benefit) if maximize_benefit else (p_j.benefit < p_i.benefit)
            h_strict = (p_j.harm < p_i.harm) if minimize_harm else (p_j.harm > p_i.harm)

            if b_better and h_better and (b_strict or h_strict):
                is_dominated = True
                break

        if is_dominated:
            dominated.append(p_i)
        else:
            frontier.append(p_i)

    # Sort frontier by benefit
    frontier.sort(key=lambda p: p.benefit, reverse=maximize_benefit)

    # Compute hypervolume indicator
    ref = PolicyPoint(name="ref", benefit=0.0, harm=1.0)
    hv = _compute_2d_hypervolume(frontier, ref)

    return ParetoFrontier(
        frontier_points=frontier,
        dominated_points=dominated,
        hypervolume=hv,
        num_evaluated=len(policies),
    )


def _compute_2d_hypervolume(
    frontier: list[PolicyPoint],
    reference: PolicyPoint,
) -> float:
    """Compute 2D hypervolume indicator (area dominated by frontier)."""
    if not frontier:
        return 0.0

    sorted_points = sorted(frontier, key=lambda p: p.benefit)
    hv = 0.0
    prev_harm = reference.harm

    for p in sorted_points:
        width = p.benefit - 0  # Measured from origin
        height = max(prev_harm - p.harm, 0)
        hv += width * height
        prev_harm = min(prev_harm, p.harm)

    return hv
