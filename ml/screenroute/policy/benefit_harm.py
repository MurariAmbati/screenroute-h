# made by murari ambati
"""Benefit-harm trade-off analysis for screening routes.

Computes multi-objective benefit-harm profiles and Pareto frontiers
for comparing screening policies.
"""

from __future__ import annotations

from dataclasses import dataclass

import torch
import torch.nn as nn


@dataclass
class BenefitHarmProfile:
    """Complete benefit-harm profile for a screening route."""
    route_name: str
    # Benefits
    cancer_detection_rate: float = 0.0
    early_stage_fraction: float = 0.0
    mortality_reduction: float = 0.0
    life_years_gained: float = 0.0
    quality_adjusted_life_years: float = 0.0
    # Harms
    false_positive_rate: float = 0.0
    overdiagnosis_rate: float = 0.0
    cumulative_radiation_mgy: float = 0.0
    biopsy_rate: float = 0.0
    anxiety_score: float = 0.0
    total_cost_usd: float = 0.0


class BenefitHarmAnalyzer(nn.Module):
    """Neural module for estimating benefit-harm profiles from state-action pairs.

    Takes a patient state and a proposed screening route (sequence of actions)
    and predicts the expected benefit-harm profile over the patient's lifetime.
    """

    def __init__(
        self,
        state_dim: int = 256,
        route_dim: int = 64,
        hidden_dim: int = 128,
        num_benefit_dims: int = 5,
        num_harm_dims: int = 6,
    ):
        super().__init__()
        # Route encoder (embeds a sequence of actions into fixed vector)
        self.route_encoder = nn.GRU(
            input_size=1,
            hidden_size=route_dim,
            num_layers=2,
            batch_first=True,
        )

        combined_dim = state_dim + route_dim

        self.benefit_head = nn.Sequential(
            nn.Linear(combined_dim, hidden_dim),
            nn.GELU(),
            nn.Linear(hidden_dim, num_benefit_dims),
            nn.Sigmoid(),
        )

        self.harm_head = nn.Sequential(
            nn.Linear(combined_dim, hidden_dim),
            nn.GELU(),
            nn.Linear(hidden_dim, num_harm_dims),
            nn.Sigmoid(),
        )

    def forward(
        self, state: torch.Tensor, route_actions: torch.Tensor
    ) -> dict[str, torch.Tensor]:
        """Predict benefit-harm profile.

        Args:
            state: (batch, state_dim) patient state.
            route_actions: (batch, seq_len, 1) sequence of action indices.

        Returns:
            Dict with 'benefits' (batch, 5) and 'harms' (batch, 6).
        """
        _, route_hidden = self.route_encoder(route_actions.float())
        route_embed = route_hidden[-1]  # Last layer hidden state

        combined = torch.cat([state, route_embed], dim=-1)

        return {
            "benefits": self.benefit_head(combined),
            "harms": self.harm_head(combined),
        }

    @staticmethod
    def is_pareto_dominated(
        profile_a: BenefitHarmProfile,
        profile_b: BenefitHarmProfile,
    ) -> bool:
        """Check if profile_a is Pareto-dominated by profile_b.

        B dominates A if B is >= A on all benefit dimensions and <= A on
        all harm dimensions, with strict inequality on at least one.
        """
        benefits_a = [
            profile_a.cancer_detection_rate,
            profile_a.early_stage_fraction,
            profile_a.mortality_reduction,
            profile_a.life_years_gained,
            profile_a.quality_adjusted_life_years,
        ]
        benefits_b = [
            profile_b.cancer_detection_rate,
            profile_b.early_stage_fraction,
            profile_b.mortality_reduction,
            profile_b.life_years_gained,
            profile_b.quality_adjusted_life_years,
        ]
        harms_a = [
            profile_a.false_positive_rate,
            profile_a.overdiagnosis_rate,
            profile_a.cumulative_radiation_mgy,
            profile_a.biopsy_rate,
            profile_a.anxiety_score,
            profile_a.total_cost_usd,
        ]
        harms_b = [
            profile_b.false_positive_rate,
            profile_b.overdiagnosis_rate,
            profile_b.cumulative_radiation_mgy,
            profile_b.biopsy_rate,
            profile_b.anxiety_score,
            profile_b.total_cost_usd,
        ]

        b_at_least = all(bb >= ba for ba, bb in zip(benefits_a, benefits_b))
        b_less_harm = all(hb <= ha for ha, hb in zip(harms_a, harms_b))
        strictly_better = any(bb > ba for ba, bb in zip(benefits_a, benefits_b)) or \
                          any(hb < ha for ha, hb in zip(harms_a, harms_b))

        return b_at_least and b_less_harm and strictly_better
