# made by murari ambati
"""Complete POMDP Screening World Model.

Integrates transition, observation, reward, and belief models into a
unified world model for breast cancer screening simulation and planning.

This is the central novelty of ScreenRoute — no existing breast cancer
screening tool models the screening process as a POMDP with a learned
world model.
"""

from __future__ import annotations

import torch
import torch.nn as nn

from screenroute.world_model.belief_updater import BeliefUpdater
from screenroute.world_model.observation_model import ObservationModel
from screenroute.world_model.reward_model import WorldModelReward
from screenroute.world_model.transition_model import TransitionModel


class ScreeningWorldModel(nn.Module):
    """Complete POMDP world model for breast cancer screening.

    Components:
    - Transition model: P(s_{t+1} | s_t, a_t) — cancer progression
    - Observation model: P(o_t | s_t, a_t) — screening outcomes
    - Reward model: R(s_t, a_t) — clinical utility
    - Belief updater: b(s_t) — posterior over hidden state

    The world model enables:
    1. Forward simulation of screening trajectories
    2. MCTS planning with look-ahead
    3. Value of Information analysis
    4. Counterfactual reasoning ("what if we had screened earlier?")
    """

    def __init__(
        self,
        state_dim: int = 256,
        hidden_state_dim: int = 32,
        obs_dim: int = 16,
        action_dim: int = 150,
        belief_dim: int = 64,
    ):
        super().__init__()
        self.state_dim = state_dim
        self.hidden_state_dim = hidden_state_dim
        self.action_dim = action_dim

        self.transition = TransitionModel(
            state_dim=state_dim,
            action_dim=action_dim,
            hidden_state_dim=hidden_state_dim,
        )
        self.observation = ObservationModel(
            hidden_state_dim=hidden_state_dim,
            action_dim=action_dim,
            obs_dim=obs_dim,
        )
        self.reward = WorldModelReward(
            hidden_state_dim=hidden_state_dim,
            action_dim=action_dim,
        )
        self.belief = BeliefUpdater(
            hidden_state_dim=hidden_state_dim,
            obs_dim=obs_dim,
            action_dim=action_dim,
            belief_dim=belief_dim,
        )

        # State-to-hidden projection (maps observable state to initial hidden state)
        self.state_to_hidden = nn.Sequential(
            nn.Linear(state_dim, 128),
            nn.GELU(),
            nn.Linear(128, hidden_state_dim),
        )

    def initialize(
        self, state: torch.Tensor
    ) -> dict[str, torch.Tensor]:
        """Initialize the world model from an observable patient state.

        Args:
            state: (batch, state_dim) initial patient state.

        Returns:
            Dict with initial hidden_state and belief.
        """
        batch_size = state.size(0)
        hidden_state = self.state_to_hidden(state)
        initial_belief = self.belief.initial_belief(batch_size, state.device)

        return {
            "hidden_state": hidden_state,
            "belief": initial_belief,
        }

    def step(
        self,
        state: torch.Tensor,
        hidden_state: torch.Tensor,
        action: torch.Tensor,
        belief: torch.Tensor,
    ) -> dict[str, torch.Tensor]:
        """Execute one step of the world model.

        Args:
            state: (batch, state_dim) current observable state.
            hidden_state: (batch, hidden_state_dim) current hidden state.
            action: (batch, action_dim) one-hot action.
            belief: (batch, belief_dim) current belief state.

        Returns:
            Dict with all next-step predictions.
        """
        # Transition: predict next hidden state
        trans_out = self.transition(state, action, hidden_state)
        next_hidden = trans_out["next_state_sample"]

        # Observation: predict what we'd see
        obs_out = self.observation(next_hidden, action)

        # Reward: compute expected reward
        reward_out = self.reward(hidden_state, action)

        # Belief update: update belief with predicted observation
        belief_out = self.belief.update(
            belief, obs_out["observation_embedding"], action
        )

        return {
            **trans_out,
            **obs_out,
            **reward_out,
            **belief_out,
            "next_hidden_state": next_hidden,
        }

    def simulate_trajectory(
        self,
        state: torch.Tensor,
        action_sequence: torch.Tensor,
        num_steps: int | None = None,
    ) -> dict[str, list[torch.Tensor]]:
        """Simulate a complete screening trajectory.

        Args:
            state: (1, state_dim) initial patient state.
            action_sequence: (1, T, action_dim) sequence of actions.
            num_steps: Number of steps to simulate (defaults to len of action_sequence).

        Returns:
            Dict of lists with per-step predictions.
        """
        init = self.initialize(state)
        hidden = init["hidden_state"]
        belief_state = init["belief"]

        T = num_steps or action_sequence.size(1)
        trajectory = {
            "hidden_states": [hidden],
            "beliefs": [belief_state],
            "rewards": [],
            "observations": [],
            "cancer_probs": [],
        }

        for t in range(T):
            action = action_sequence[:, t, :]
            step_out = self.step(state, hidden, action, belief_state)

            hidden = step_out["next_hidden_state"]
            belief_state = step_out["belief"]

            trajectory["hidden_states"].append(hidden)
            trajectory["beliefs"].append(belief_state)
            trajectory["rewards"].append(step_out["total_reward"])
            trajectory["observations"].append(step_out["observation_embedding"])
            trajectory["cancer_probs"].append(step_out["cancer_probability"])

        return trajectory

    def compute_kl_loss(
        self,
        prior_mean: torch.Tensor,
        prior_logvar: torch.Tensor,
        posterior_mean: torch.Tensor,
        posterior_logvar: torch.Tensor,
    ) -> torch.Tensor:
        """KL divergence between prior and posterior for ELBO training."""
        kl = 0.5 * (
            posterior_logvar.exp() / prior_logvar.exp()
            + (prior_mean - posterior_mean).pow(2) / prior_logvar.exp()
            - 1
            + prior_logvar - posterior_logvar
        )
        return kl.sum(dim=-1).mean()
