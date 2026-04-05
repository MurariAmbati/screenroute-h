# made by murari ambati
"""Bayesian belief updater for the POMDP.

Maintains and updates the belief state (probability distribution over
hidden cancer states) given new observations from screening.
"""

from __future__ import annotations

import torch
import torch.nn as nn
import torch.nn.functional as F


class BeliefUpdater(nn.Module):
    """Neural belief updater for the screening POMDP.

    Maintains a parametric belief state b(s) as a distribution over
    hidden cancer states, updating it via Bayes' rule when new
    observations arrive:

        b'(s') ∝ P(o | s', a) × Σ_s P(s' | s, a) × b(s)

    Uses a neural network to approximate this belief update for
    computational efficiency.
    """

    def __init__(
        self,
        hidden_state_dim: int = 32,
        obs_dim: int = 16,
        action_dim: int = 150,
        belief_dim: int = 64,
        num_particles: int = 100,
    ):
        super().__init__()
        self.hidden_state_dim = hidden_state_dim
        self.belief_dim = belief_dim
        self.num_particles = num_particles

        # Belief encoding
        self.belief_encoder = nn.Sequential(
            nn.Linear(belief_dim, 128),
            nn.GELU(),
            nn.Linear(128, belief_dim),
        )

        # Update network: combines current belief with new observation
        update_input = belief_dim + obs_dim + action_dim
        self.update_network = nn.Sequential(
            nn.Linear(update_input, 256),
            nn.LayerNorm(256),
            nn.GELU(),
            nn.Linear(256, 128),
            nn.GELU(),
        )

        # Output: new belief parameters (mean and log-variance)
        self.belief_mean = nn.Linear(128, belief_dim)
        self.belief_logvar = nn.Linear(128, belief_dim)

        # Cancer probability head (from belief state)
        self.cancer_prob_head = nn.Sequential(
            nn.Linear(belief_dim, 32),
            nn.GELU(),
            nn.Linear(32, 1),
            nn.Sigmoid(),
        )

        # Stage distribution head (conditional on cancer)
        self.stage_head = nn.Sequential(
            nn.Linear(belief_dim, 32),
            nn.GELU(),
            nn.Linear(32, 5),  # Stage 0 (DCIS), I, II, III, IV
        )

    def initial_belief(self, batch_size: int, device: torch.device) -> torch.Tensor:
        """Create initial uniform-ish belief state."""
        return torch.zeros(batch_size, self.belief_dim, device=device)

    def update(
        self,
        belief: torch.Tensor,
        observation: torch.Tensor,
        action: torch.Tensor,
    ) -> dict[str, torch.Tensor]:
        """Update belief state given new observation.

        Args:
            belief: (batch, belief_dim) current belief state.
            observation: (batch, obs_dim) embedding of the screening observation.
            action: (batch, action_dim) action taken.

        Returns:
            Dict with new_belief, cancer_probability, stage_distribution.
        """
        combined = torch.cat([belief, observation, action], dim=-1)
        h = self.update_network(combined)

        new_belief_mean = self.belief_mean(h)
        new_belief_logvar = self.belief_logvar(h).clamp(-10, 2)

        # Reparameterize for differentiability
        std = (0.5 * new_belief_logvar).exp()
        new_belief = new_belief_mean + std * torch.randn_like(std)

        # Derive clinical interpretations from belief
        cancer_prob = self.cancer_prob_head(new_belief)
        stage_dist = torch.softmax(self.stage_head(new_belief), dim=-1)

        return {
            "belief": new_belief,
            "belief_mean": new_belief_mean,
            "belief_logvar": new_belief_logvar,
            "cancer_probability": cancer_prob,
            "stage_distribution": stage_dist,
        }

    def entropy(self, belief_mean: torch.Tensor, belief_logvar: torch.Tensor) -> torch.Tensor:
        """Compute belief entropy (uncertainty about hidden state)."""
        # Entropy of multivariate Gaussian
        return 0.5 * (self.belief_dim * (1 + torch.log(torch.tensor(2 * 3.14159265))) + belief_logvar.sum(dim=-1))
