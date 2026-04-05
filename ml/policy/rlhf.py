# made by murari ambati
"""
Reinforcement Learning from Human Feedback (RLHF) for screening policies.

Learns a reward model from clinician preferences over screening policy
trajectories, then fine-tunes the POMDP policy using PPO.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import torch
import torch.nn as nn
import torch.nn.functional as F


@dataclass
class PolicyTrajectory:
    patient_features: list[dict]
    actions: list[int]           # screening decisions at each step
    observations: list[dict]     # results, risk updates
    cumulative_outcomes: dict = field(default_factory=dict)


@dataclass
class PreferenceComparison:
    trajectory_a: PolicyTrajectory
    trajectory_b: PolicyTrajectory
    preferred: int  # 0 = A preferred, 1 = B preferred, 2 = tie
    annotator_id: str = ""
    confidence: float = 1.0


class RewardModel(nn.Module):
    """
    Learn a reward function from clinician preference comparisons.
    
    Uses the Bradley-Terry model: P(A > B) = σ(r(A) - r(B))
    where r is the learned reward and σ is the sigmoid function.
    """

    def __init__(
        self,
        state_dim: int = 64,
        action_dim: int = 10,
        hidden_dim: int = 128,
    ):
        super().__init__()
        self.state_encoder = nn.Sequential(
            nn.Linear(state_dim, hidden_dim),
            nn.GELU(),
            nn.Linear(hidden_dim, hidden_dim),
        )
        self.action_encoder = nn.Embedding(action_dim, hidden_dim)
        self.reward_head = nn.Sequential(
            nn.Linear(hidden_dim * 2, hidden_dim),
            nn.GELU(),
            nn.Dropout(0.1),
            nn.Linear(hidden_dim, 64),
            nn.GELU(),
            nn.Linear(64, 1),
        )

    def forward(
        self,
        states: torch.Tensor,
        actions: torch.Tensor,
    ) -> torch.Tensor:
        s_enc = self.state_encoder(states)
        a_enc = self.action_encoder(actions)
        return self.reward_head(torch.cat([s_enc, a_enc], dim=-1))

    def compute_trajectory_reward(
        self,
        states: torch.Tensor,    # (T, state_dim)
        actions: torch.Tensor,   # (T,)
    ) -> torch.Tensor:
        step_rewards = self.forward(states, actions)
        return step_rewards.sum()


class PreferenceRewardLoss(nn.Module):
    """Bradley-Terry preference loss for reward model training."""

    def forward(
        self,
        reward_a: torch.Tensor,
        reward_b: torch.Tensor,
        preference: torch.Tensor,
    ) -> torch.Tensor:
        # P(A > B) = σ(r_A - r_B)
        logit = reward_a - reward_b

        # preference: 0 = A, 1 = B, convert to targets
        targets = 1.0 - preference.float()  # A preferred -> target 1

        return F.binary_cross_entropy_with_logits(logit.squeeze(), targets)


class PPOPolicyOptimizer:
    """
    Proximal Policy Optimization for fine-tuning screening policy.
    
    Uses the learned reward model to provide rewards for the
    POMDP screening policy, optimizing with clipped surrogate objective.
    """

    def __init__(
        self,
        policy: nn.Module,
        reward_model: RewardModel,
        lr: float = 3e-4,
        clip_epsilon: float = 0.2,
        gamma: float = 0.99,
        gae_lambda: float = 0.95,
        value_coeff: float = 0.5,
        entropy_coeff: float = 0.01,
    ):
        self.policy = policy
        self.reward_model = reward_model
        self.optimizer = torch.optim.Adam(policy.parameters(), lr=lr)
        self.clip_eps = clip_epsilon
        self.gamma = gamma
        self.gae_lambda = gae_lambda
        self.value_coeff = value_coeff
        self.entropy_coeff = entropy_coeff

    def compute_gae(
        self,
        rewards: torch.Tensor,
        values: torch.Tensor,
        dones: torch.Tensor,
    ) -> tuple[torch.Tensor, torch.Tensor]:
        """Compute Generalized Advantage Estimation."""
        advantages = torch.zeros_like(rewards)
        last_gae = 0.0

        for t in reversed(range(len(rewards))):
            if t == len(rewards) - 1:
                next_value = 0.0
            else:
                next_value = values[t + 1]

            delta = rewards[t] + self.gamma * next_value * (1 - dones[t]) - values[t]
            last_gae = delta + self.gamma * self.gae_lambda * (1 - dones[t]) * last_gae
            advantages[t] = last_gae

        returns = advantages + values
        return advantages, returns

    def update(
        self,
        states: torch.Tensor,
        actions: torch.Tensor,
        old_log_probs: torch.Tensor,
        advantages: torch.Tensor,
        returns: torch.Tensor,
        n_epochs: int = 4,
    ) -> dict[str, float]:
        """PPO update step."""
        losses = {"policy": 0.0, "value": 0.0, "entropy": 0.0}
        advantages = (advantages - advantages.mean()) / (advantages.std() + 1e-8)

        for _ in range(n_epochs):
            policy_out = self.policy(states)
            if isinstance(policy_out, dict):
                action_logits = policy_out.get("action_logits", policy_out.get("logits"))
                values = policy_out.get("values", torch.zeros(states.size(0)))
            else:
                action_logits = policy_out
                values = torch.zeros(states.size(0), device=states.device)

            dist = torch.distributions.Categorical(logits=action_logits)
            log_probs = dist.log_prob(actions)
            entropy = dist.entropy().mean()

            ratio = torch.exp(log_probs - old_log_probs)
            surr1 = ratio * advantages
            surr2 = torch.clamp(ratio, 1 - self.clip_eps, 1 + self.clip_eps) * advantages
            policy_loss = -torch.min(surr1, surr2).mean()

            value_loss = F.mse_loss(values.squeeze(), returns)

            loss = policy_loss + self.value_coeff * value_loss - self.entropy_coeff * entropy

            self.optimizer.zero_grad()
            loss.backward()
            torch.nn.utils.clip_grad_norm_(self.policy.parameters(), 0.5)
            self.optimizer.step()

            losses["policy"] += policy_loss.item()
            losses["value"] += value_loss.item()
            losses["entropy"] += entropy.item()

        return {k: v / n_epochs for k, v in losses.items()}


class ClinicalRewardShaping:
    """
    Domain-specific reward shaping for breast cancer screening.
    
    Combines the learned reward with clinical constraints:
    - Guideline adherence bonus
    - Equity constraint penalties
    - Radiation exposure penalties
    - False positive / overdiagnosis costs
    """

    def __init__(
        self,
        max_radiation_msv_annual: float = 3.0,
        equity_weight: float = 0.2,
        overdiagnosis_cost: float = -2.0,
        early_detection_reward: float = 5.0,
    ):
        self.max_rad = max_radiation_msv_annual
        self.equity_weight = equity_weight
        self.overdiagnosis_cost = overdiagnosis_cost
        self.early_detection_reward = early_detection_reward

    def shape_reward(
        self,
        learned_reward: float,
        clinical_info: dict,
    ) -> float:
        shaped = learned_reward

        # Early detection bonus
        if clinical_info.get("detected_early", False):
            shaped += self.early_detection_reward

        # Overdiagnosis penalty
        if clinical_info.get("overdiagnosis", False):
            shaped += self.overdiagnosis_cost

        # Radiation constraint
        annual_rad = clinical_info.get("annual_radiation_msv", 0)
        if annual_rad > self.max_rad:
            shaped -= (annual_rad - self.max_rad) * 0.5

        # Equity: penalize if recommendation differs by race for same risk
        disparity = clinical_info.get("racial_disparity_score", 0)
        shaped -= self.equity_weight * disparity

        return shaped
