# made by murari ambati
"""Reward model for screening policy optimization.

Defines the multi-objective reward function balancing cancer detection benefits
against screening harms (false positives, overdiagnosis, radiation, anxiety).
"""

from __future__ import annotations

from dataclasses import dataclass

import torch
import torch.nn as nn


@dataclass
class RewardWeights:
    """Configurable weights for benefit-harm components.

    Default weights reflect clinical consensus but can be adjusted
    per-patient based on shared decision-making preferences.
    """
    cancer_detection: float = 10.0          # Detecting true cancer
    early_detection_bonus: float = 5.0      # Stage I vs later stages
    false_positive_penalty: float = -2.0    # Unnecessary recall/biopsy
    overdiagnosis_penalty: float = -3.0     # Detecting indolent cancer
    radiation_penalty: float = -0.1         # Per-screening radiation dose
    anxiety_penalty: float = -0.5           # Time under surveillance stress
    cost_penalty: float = -0.05            # Financial burden factor
    missed_cancer_penalty: float = -15.0    # Interval cancer (false negative)
    screening_utility: float = -0.2         # Inconvenience per screen


class RewardModel(nn.Module):
    """Neural reward model trained on clinician-annotated screening outcomes.

    The reward model captures nuanced trade-offs that are difficult to specify
    analytically, learned from expert preferences over screening trajectories.
    """

    def __init__(
        self,
        state_dim: int = 256,
        action_dim: int = 150,
        hidden_dim: int = 128,
        dropout: float = 0.1,
    ):
        super().__init__()
        self.analytical_weights = RewardWeights()

        # Neural component: learns residual reward beyond analytical formula
        self.neural_reward = nn.Sequential(
            nn.Linear(state_dim + action_dim, hidden_dim),
            nn.LayerNorm(hidden_dim),
            nn.GELU(),
            nn.Dropout(dropout),
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.GELU(),
            nn.Linear(hidden_dim // 2, 1),
        )

        # Separate heads for decomposed reward components
        self.benefit_head = nn.Sequential(
            nn.Linear(state_dim + action_dim, 64),
            nn.GELU(),
            nn.Linear(64, 3),  # detection, early_detection, lives_saved
        )
        self.harm_head = nn.Sequential(
            nn.Linear(state_dim + action_dim, 64),
            nn.GELU(),
            nn.Linear(64, 4),  # false_pos, overdiag, radiation, anxiety
        )

    def forward(
        self,
        state: torch.Tensor,
        action: torch.Tensor,
    ) -> dict[str, torch.Tensor]:
        """Compute decomposed reward for state-action pair.

        Args:
            state: (batch, state_dim) patient state.
            action: (batch, action_dim) one-hot action.

        Returns:
            Dict with total_reward, benefits, harms, and neural_residual.
        """
        sa = torch.cat([state, action], dim=-1)

        benefits = self.benefit_head(sa)   # (batch, 3)
        harms = self.harm_head(sa)         # (batch, 4)

        # Analytical reward from weights
        w = self.analytical_weights
        analytical = (
            benefits[:, 0:1] * w.cancer_detection
            + benefits[:, 1:2] * w.early_detection_bonus
            + harms[:, 0:1] * w.false_positive_penalty
            + harms[:, 1:2] * w.overdiagnosis_penalty
            + harms[:, 2:3] * w.radiation_penalty
            + harms[:, 3:4] * w.anxiety_penalty
        )

        # Neural residual captures complex interactions
        neural = self.neural_reward(sa)

        total_reward = analytical + neural

        return {
            "total_reward": total_reward,
            "analytical_reward": analytical,
            "neural_residual": neural,
            "benefits": benefits,
            "harms": harms,
        }

    def compute_analytical_reward(self, outcome: dict[str, float]) -> float:
        """Compute reward from a known screening outcome (for training data)."""
        w = self.analytical_weights
        reward = 0.0
        reward += outcome.get("cancer_detected", 0) * w.cancer_detection
        reward += outcome.get("early_stage", 0) * w.early_detection_bonus
        reward += outcome.get("false_positive", 0) * w.false_positive_penalty
        reward += outcome.get("overdiagnosis", 0) * w.overdiagnosis_penalty
        reward += outcome.get("radiation_dose", 0) * w.radiation_penalty
        reward += outcome.get("anxiety_months", 0) * w.anxiety_penalty
        reward += outcome.get("missed_cancer", 0) * w.missed_cancer_penalty
        reward += outcome.get("num_screens", 0) * w.screening_utility
        return reward
