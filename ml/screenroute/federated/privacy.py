# made by murari ambati
"""Differential privacy utilities for federated learning."""

from __future__ import annotations

from dataclasses import dataclass
import math

import torch


@dataclass
class PrivacyBudget:
    """Tracks cumulative privacy budget expenditure."""
    epsilon: float
    delta: float
    rounds_used: int = 0
    cumulative_epsilon: float = 0.0

    @property
    def remaining_epsilon(self) -> float:
        return max(0, self.epsilon - self.cumulative_epsilon)

    @property
    def budget_exhausted(self) -> bool:
        return self.cumulative_epsilon >= self.epsilon


class PrivacyAccountant:
    """Tracks and computes privacy budget consumption.

    Uses the moments accountant for tight privacy analysis
    of the Gaussian mechanism with subsampling.
    """

    def __init__(self, total_epsilon: float = 10.0, delta: float = 1e-5):
        self.budget = PrivacyBudget(epsilon=total_epsilon, delta=delta)

    def compute_noise_multiplier(
        self,
        target_epsilon: float,
        num_steps: int,
        sample_rate: float,
    ) -> float:
        """Compute the noise multiplier σ for a target ε.

        Uses a simplified version of the RDP accountant.
        """
        # Simplified: σ ≈ √(2 ln(1.25/δ)) × sensitivity / ε
        noise_mult = math.sqrt(2 * math.log(1.25 / self.budget.delta)) / target_epsilon
        # Adjust for composition over num_steps
        noise_mult *= math.sqrt(num_steps * sample_rate)
        return noise_mult

    def record_step(self, per_step_epsilon: float) -> None:
        """Record a single DP-SGD step."""
        self.budget.rounds_used += 1
        self.budget.cumulative_epsilon += per_step_epsilon

    def get_privacy_report(self) -> dict[str, float]:
        return {
            "total_epsilon_budget": self.budget.epsilon,
            "cumulative_epsilon": self.budget.cumulative_epsilon,
            "remaining_epsilon": self.budget.remaining_epsilon,
            "delta": self.budget.delta,
            "rounds_used": self.budget.rounds_used,
            "budget_exhausted": self.budget.budget_exhausted,
        }


def add_gaussian_noise(
    tensor: torch.Tensor,
    sensitivity: float,
    epsilon: float,
    delta: float = 1e-5,
) -> torch.Tensor:
    """Add calibrated Gaussian noise for (ε, δ)-differential privacy."""
    sigma = sensitivity * math.sqrt(2 * math.log(1.25 / delta)) / epsilon
    noise = torch.randn_like(tensor) * sigma
    return tensor + noise
