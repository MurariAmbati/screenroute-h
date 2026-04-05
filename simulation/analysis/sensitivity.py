# made by murari ambati
"""Sensitivity analysis for simulation parameters."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

import numpy as np

from ..engine.monte_carlo import MonteCarloSimulator, SimulationConfig, SimulationResult


@dataclass
class SensitivityResult:
    """Result from sensitivity analysis."""
    parameter_name: str
    parameter_values: list[float]
    outcomes: list[dict[str, float]]
    tornado_data: dict[str, tuple[float, float]]  # outcome → (low, high)


class SensitivityAnalyzer:
    """One-at-a-time and tornado sensitivity analysis."""

    def __init__(self, simulator: MonteCarloSimulator):
        self.simulator = simulator

    def one_way_sensitivity(
        self,
        parameter_name: str,
        values: list[float],
        base_config: dict[str, Any],
        run_fn: Callable[[dict[str, Any]], SimulationResult],
    ) -> SensitivityResult:
        """Run one-way sensitivity analysis varying a single parameter."""
        outcomes = []
        for val in values:
            config = {**base_config, parameter_name: val}
            result = run_fn(config)
            outcomes.append({
                "mean_reward": result.mean_reward,
                "cancer_detection_rate": result.cancer_detection_rate,
                "mean_false_positives": result.mean_false_positives,
                "mean_screens": result.mean_screens,
            })

        # Tornado data: range of each outcome
        tornado = {}
        for key in outcomes[0]:
            vals = [o[key] for o in outcomes]
            tornado[key] = (min(vals), max(vals))

        return SensitivityResult(
            parameter_name=parameter_name,
            parameter_values=values,
            outcomes=outcomes,
            tornado_data=tornado,
        )
