# made by murari ambati
"""POMDP reward model for the world model.

Defines the reward signal as a function of hidden state, action, and outcome,
capturing the clinical utilities of screening decisions.
"""

from __future__ import annotations

import torch
import torch.nn as nn


class WorldModelReward(nn.Module):
    """Reward model within the POMDP framework.

    Unlike the policy reward model (which is used during policy training),
    this reward model is part of the world model and predicts rewards from
    the true hidden state. Used during MCTS simulation and trajectory
    evaluation.

    R(s, a) = benefit(s, a) - harm(a) - cost(a)
    """

    def __init__(
        self,
        hidden_state_dim: int = 32,
        action_dim: int = 150,
        hidden_dim: int = 64,
    ):
        super().__init__()

        combined = hidden_state_dim + action_dim

        self.reward_net = nn.Sequential(
            nn.Linear(combined, hidden_dim),
            nn.GELU(),
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.GELU(),
        )

        # Decomposed reward components
        self.detection_reward = nn.Sequential(nn.Linear(hidden_dim // 2, 1), nn.Sigmoid())
        self.harm_cost = nn.Sequential(nn.Linear(hidden_dim // 2, 1), nn.Sigmoid())
        self.total_reward = nn.Linear(hidden_dim // 2, 1)

    def forward(
        self,
        hidden_state: torch.Tensor,
        action: torch.Tensor,
    ) -> dict[str, torch.Tensor]:
        """Compute reward components.

        Returns:
            Dict with total_reward, detection_benefit, harm_cost.
        """
        combined = torch.cat([hidden_state, action], dim=-1)
        h = self.reward_net(combined)

        return {
            "total_reward": self.total_reward(h),
            "detection_benefit": self.detection_reward(h),
            "harm_cost": self.harm_cost(h),
        }
