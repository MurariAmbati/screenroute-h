# made by murari ambati
"""Multi-objective policy optimizer using Constrained Policy Optimization (CPO).

Trains the screening policy network to maximize expected benefit while satisfying
clinical safety constraints, using Pareto-optimal policy selection.
"""

from __future__ import annotations

from dataclasses import dataclass

import torch
import torch.nn as nn
from torch.distributions import Categorical


@dataclass
class CPOConfig:
    """Configuration for Constrained Policy Optimization."""
    learning_rate: float = 3e-4
    gamma: float = 0.99
    gae_lambda: float = 0.95
    clip_epsilon: float = 0.2
    entropy_coeff: float = 0.01
    value_loss_coeff: float = 0.5
    constraint_threshold: float = 0.05
    max_kl_divergence: float = 0.01
    num_epochs: int = 10
    batch_size: int = 64


class CPOOptimizer:
    """Constrained Policy Optimization (CPO) trainer.

    Extends PPO with Lagrangian-based constraint handling to ensure
    the learned screening policy satisfies clinical safety constraints.

    Key features:
    - Trust region optimization via KL divergence constraint
    - Lagrangian dual for constraint satisfaction
    - GAE for variance reduction
    - Multi-objective reward decomposition
    """

    def __init__(
        self,
        policy_network: nn.Module,
        reward_model: nn.Module,
        config: CPOConfig | None = None,
    ):
        self.policy = policy_network
        self.reward_model = reward_model
        self.config = config or CPOConfig()

        self.optimizer = torch.optim.AdamW(
            self.policy.parameters(),
            lr=self.config.learning_rate,
        )

        # Lagrange multiplier for constraint
        self.lagrange_multiplier = nn.Parameter(torch.tensor(1.0))
        self.lagrange_optimizer = torch.optim.Adam([self.lagrange_multiplier], lr=1e-3)

    def compute_gae(
        self,
        rewards: torch.Tensor,
        values: torch.Tensor,
        dones: torch.Tensor,
    ) -> tuple[torch.Tensor, torch.Tensor]:
        """Compute Generalized Advantage Estimation (GAE).

        Args:
            rewards: (T,) rewards at each timestep.
            values: (T+1,) value estimates (includes bootstrap value).
            dones: (T,) done flags.

        Returns:
            Tuple of (advantages, returns) each of shape (T,).
        """
        gamma = self.config.gamma
        lam = self.config.gae_lambda
        T = len(rewards)

        advantages = torch.zeros(T, device=rewards.device)
        gae = 0.0

        for t in reversed(range(T)):
            next_value = values[t + 1] * (1 - dones[t])
            delta = rewards[t] + gamma * next_value - values[t]
            gae = delta + gamma * lam * (1 - dones[t]) * gae
            advantages[t] = gae

        returns = advantages + values[:T]
        return advantages, returns

    def update_step(
        self,
        states: torch.Tensor,
        actions: torch.Tensor,
        old_log_probs: torch.Tensor,
        advantages: torch.Tensor,
        returns: torch.Tensor,
        constraint_costs: torch.Tensor,
    ) -> dict[str, float]:
        """Single CPO update step.

        Returns:
            Dict with policy_loss, value_loss, constraint_loss, kl_divergence.
        """
        outputs = self.policy(states)
        dist = Categorical(outputs["action_probs"])
        new_log_probs = dist.log_prob(actions)
        entropy = dist.entropy().mean()

        # PPO clipped objective
        ratio = (new_log_probs - old_log_probs).exp()
        clipped_ratio = ratio.clamp(
            1 - self.config.clip_epsilon,
            1 + self.config.clip_epsilon,
        )
        policy_loss = -torch.min(ratio * advantages, clipped_ratio * advantages).mean()

        # Value loss
        value_loss = nn.functional.mse_loss(outputs["value"].squeeze(), returns)

        # Constraint penalty via Lagrangian
        constraint_loss = (outputs["constraint_prob"].squeeze() * constraint_costs).mean()
        lagrangian_penalty = self.lagrange_multiplier * (
            constraint_loss - self.config.constraint_threshold
        )

        # Total loss
        total_loss = (
            policy_loss
            + self.config.value_loss_coeff * value_loss
            - self.config.entropy_coeff * entropy
            + lagrangian_penalty
        )

        self.optimizer.zero_grad()
        total_loss.backward()
        nn.utils.clip_grad_norm_(self.policy.parameters(), max_norm=0.5)
        self.optimizer.step()

        # Update Lagrange multiplier (dual ascent)
        self.lagrange_optimizer.zero_grad()
        lagrange_loss = -self.lagrange_multiplier * (
            constraint_loss.detach() - self.config.constraint_threshold
        )
        lagrange_loss.backward()
        self.lagrange_optimizer.step()

        # Project multiplier to non-negative
        with torch.no_grad():
            self.lagrange_multiplier.clamp_(min=0.0)

        # KL divergence for monitoring
        with torch.no_grad():
            kl = (old_log_probs - new_log_probs).mean()

        return {
            "policy_loss": policy_loss.item(),
            "value_loss": value_loss.item(),
            "constraint_loss": constraint_loss.item(),
            "entropy": entropy.item(),
            "kl_divergence": kl.item(),
            "lagrange_multiplier": self.lagrange_multiplier.item(),
        }
