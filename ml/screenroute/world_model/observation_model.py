# made by murari ambati
"""POMDP observation model for breast cancer screening.

Maps hidden cancer state to observable screening outcomes
(mammographic findings, BI-RADS, density measurements).
"""

from __future__ import annotations

import torch
import torch.nn as nn


class ObservationModel(nn.Module):
    """Learned observation model: P(o_t | s_t, a_t).

    Maps the hidden cancer state to the probability distribution over
    observable screening outcomes. The observations depend on both the
    true cancer state AND the screening action taken (e.g., MRI vs
    mammogram have different sensitivity/specificity profiles).

    Observation space includes:
    - BI-RADS assessment (0-6)
    - Breast density (A-D)
    - Number of findings
    - Finding characteristics (size, morphology)
    - Recall probability
    """

    def __init__(
        self,
        hidden_state_dim: int = 32,
        action_dim: int = 150,
        obs_dim: int = 16,
        hidden_dim: int = 128,
    ):
        super().__init__()
        combined_dim = hidden_state_dim + action_dim

        self.obs_network = nn.Sequential(
            nn.Linear(combined_dim, hidden_dim),
            nn.LayerNorm(hidden_dim),
            nn.GELU(),
            nn.Linear(hidden_dim, hidden_dim),
            nn.GELU(),
        )

        # Modality-specific observation heads
        # Different imaging modalities have different sensitivity
        self.birads_head = nn.Linear(hidden_dim, 7)       # BI-RADS 0-6
        self.density_head = nn.Linear(hidden_dim, 4)      # A-D
        self.findings_head = nn.Linear(hidden_dim, 1)     # Expected num findings
        self.recall_head = nn.Linear(hidden_dim, 1)       # Recall probability

        # Continuous observation for embedding
        self.obs_embedding = nn.Sequential(
            nn.Linear(hidden_dim, obs_dim),
            nn.LayerNorm(obs_dim),
        )

    def forward(
        self,
        hidden_state: torch.Tensor,
        action: torch.Tensor,
    ) -> dict[str, torch.Tensor]:
        """Generate observation distribution from hidden state.

        Args:
            hidden_state: (batch, hidden_state_dim) true cancer state.
            action: (batch, action_dim) screening action taken.

        Returns:
            Dict with observation probabilities and embedded observation.
        """
        combined = torch.cat([hidden_state, action], dim=-1)
        h = self.obs_network(combined)

        birads_probs = torch.softmax(self.birads_head(h), dim=-1)
        density_probs = torch.softmax(self.density_head(h), dim=-1)
        num_findings = torch.softplus(self.findings_head(h))
        recall_prob = torch.sigmoid(self.recall_head(h))

        obs_embedding = self.obs_embedding(h)

        return {
            "birads_probs": birads_probs,
            "density_probs": density_probs,
            "expected_findings": num_findings,
            "recall_probability": recall_prob,
            "observation_embedding": obs_embedding,
        }

    def log_probability(
        self,
        hidden_state: torch.Tensor,
        action: torch.Tensor,
        observation: dict[str, torch.Tensor],
    ) -> torch.Tensor:
        """Compute log P(observation | hidden_state, action).

        Used by the belief updater for Bayesian state estimation.
        """
        pred = self.forward(hidden_state, action)

        # BI-RADS log-likelihood
        birads_ll = torch.log(
            pred["birads_probs"].gather(1, observation["birads"].unsqueeze(1)) + 1e-10
        )

        # Density log-likelihood
        density_ll = torch.log(
            pred["density_probs"].gather(1, observation["density"].unsqueeze(1)) + 1e-10
        )

        return birads_ll + density_ll
