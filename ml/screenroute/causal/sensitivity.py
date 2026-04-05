# made by murari ambati
"""Sensitivity analysis for causal effect estimates.

Tests robustness of causal conclusions to unmeasured confounding
and model misspecification.
"""

from __future__ import annotations

from dataclasses import dataclass

import torch


@dataclass
class SensitivityResult:
    """Result of a sensitivity analysis."""
    original_ate: float
    adjusted_ate_range: tuple[float, float]
    e_value: float
    robustness_level: str  # "robust", "moderate", "fragile"
    confounding_strength_threshold: float


class RosenbaumSensitivity:
    """Rosenbaum sensitivity analysis for observational studies.

    Tests how strong unmeasured confounding would need to be (gamma)
    to change the causal conclusion.
    """

    def analyze(
        self,
        treated_outcomes: torch.Tensor,
        control_outcomes: torch.Tensor,
        gamma_values: list[float] | None = None,
    ) -> dict[str, list[float]]:
        """Run sensitivity analysis over a range of gamma values.

        Args:
            treated_outcomes: (N_t,) outcomes for treated units.
            control_outcomes: (N_c,) outcomes for control units.
            gamma_values: Range of confounding strengths to test.

        Returns:
            Dict with gamma values and corresponding p-value bounds.
        """
        gamma_values = gamma_values or [1.0, 1.5, 2.0, 2.5, 3.0, 4.0, 5.0]
        results = {"gamma": gamma_values, "upper_bound_pvalue": [], "significant": []}

        observed_diff = treated_outcomes.mean() - control_outcomes.mean()
        pooled_std = torch.cat([treated_outcomes, control_outcomes]).std()

        for gamma in gamma_values:
            # Approximate bound on bias from confounding at strength gamma
            max_bias = pooled_std * torch.log(torch.tensor(gamma))
            adjusted_diff = observed_diff.abs() - max_bias

            # Approximate p-value (simplified)
            z_stat = adjusted_diff / (pooled_std / (len(treated_outcomes) ** 0.5))
            p_value = 1 - 0.5 * (1 + torch.erf(z_stat / (2 ** 0.5)))

            results["upper_bound_pvalue"].append(p_value.item())
            results["significant"].append(p_value.item() < 0.05)

        return results

    def compute_e_value(self, ate: float, se: float) -> float:
        """Compute the E-value: minimum confounding strength to explain away the effect.

        E-value = RR + sqrt(RR * (RR - 1))
        where RR is the point estimate risk ratio.
        """
        if ate <= 0:
            return 1.0

        # Approximate RR from ATE (assuming baseline risk ~0.1)
        baseline_risk = 0.1
        rr = (baseline_risk + ate) / baseline_risk
        e_value = rr + (rr * (rr - 1)) ** 0.5
        return e_value
