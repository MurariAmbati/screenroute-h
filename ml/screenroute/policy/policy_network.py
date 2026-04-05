# made by murari ambati
"""Screening policy network.

Deep reinforcement learning policy that maps patient state to screening action
distributions, trained to optimize benefit-harm trade-offs.
"""

from __future__ import annotations

import torch
import torch.nn as nn
from torch.distributions import Categorical

from screenroute.policy.action_space import ScreeningAction


class ScreeningPolicyNetwork(nn.Module):
    """Actor-critic policy network for screening action selection.

    Architecture:
    - Shared encoder processes the patient state
    - Actor head outputs action probabilities (policy π)
    - Critic head outputs state value estimate V(s)
    - Constraint head outputs constraint violation probability

    The policy is trained with constrained policy optimization (CPO)
    to ensure clinical safety constraints are satisfied.
    """

    def __init__(
        self,
        state_dim: int = 256,
        action_dim: int | None = None,
        hidden_dim: int = 256,
        num_layers: int = 3,
        dropout: float = 0.1,
    ):
        super().__init__()
        self.action_dim = action_dim or ScreeningAction.total_actions()

        # Shared encoder
        layers: list[nn.Module] = []
        prev = state_dim
        for _ in range(num_layers - 1):
            layers.extend([
                nn.Linear(prev, hidden_dim),
                nn.LayerNorm(hidden_dim),
                nn.GELU(),
                nn.Dropout(dropout),
            ])
            prev = hidden_dim
        self.shared_encoder = nn.Sequential(*layers)

        # Actor head (policy)
        self.actor = nn.Sequential(
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.GELU(),
            nn.Linear(hidden_dim // 2, self.action_dim),
        )

        # Critic head (value function)
        self.critic = nn.Sequential(
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.GELU(),
            nn.Linear(hidden_dim // 2, 1),
        )

        # Constraint head (safety violations)
        self.constraint_head = nn.Sequential(
            nn.Linear(hidden_dim, hidden_dim // 4),
            nn.GELU(),
            nn.Linear(hidden_dim // 4, 1),
            nn.Sigmoid(),
        )

    def forward(self, state: torch.Tensor) -> dict[str, torch.Tensor]:
        """Compute policy, value, and constraint outputs.

        Args:
            state: (batch, state_dim) patient state vector.

        Returns:
            Dict with action_logits, action_probs, value, constraint_prob.
        """
        h = self.shared_encoder(state)
        action_logits = self.actor(h)
        action_probs = torch.softmax(action_logits, dim=-1)
        value = self.critic(h)
        constraint_prob = self.constraint_head(h)

        return {
            "action_logits": action_logits,
            "action_probs": action_probs,
            "value": value,
            "constraint_prob": constraint_prob,
        }

    def select_action(
        self, state: torch.Tensor, deterministic: bool = False
    ) -> tuple[int, dict[str, torch.Tensor]]:
        """Select a screening action from the current state.

        Args:
            state: (1, state_dim) single patient state.
            deterministic: If True, select argmax action.

        Returns:
            Tuple of (action_index, policy_outputs).
        """
        with torch.no_grad():
            outputs = self.forward(state)

        if deterministic:
            action_idx = outputs["action_probs"].argmax(dim=-1).item()
        else:
            dist = Categorical(outputs["action_probs"])
            action_idx = dist.sample().item()

        return action_idx, outputs

    def get_action_details(self, action_idx: int) -> ScreeningAction:
        """Convert flat action index to structured ScreeningAction."""
        return ScreeningAction.from_index(action_idx)
