# made by murari ambati
"""POMDP transition model for breast cancer screening.

Models the hidden state dynamics of cancer presence, progression, and
detectability as a function of screening actions.
"""

from __future__ import annotations

import torch
import torch.nn as nn


class TransitionModel(nn.Module):
    """Learned transition model: P(s_{t+1} | s_t, a_t).

    The hidden state includes:
    - Cancer presence probability
    - Cancer stage (if present)
    - Tumor growth rate
    - Detectability (size-dependent)
    - Breast tissue changes (density evolution)

    The transition model captures:
    - Natural cancer progression (growth, stage transitions)
    - Density changes with aging/HRT
    - Intervention effects (biopsy → detection, risk-reducing meds)
    """

    HIDDEN_STATE_DIM = 32  # Latent cancer state dimension

    def __init__(
        self,
        state_dim: int = 256,
        action_dim: int = 150,
        hidden_state_dim: int = 32,
        hidden_dim: int = 256,
        num_layers: int = 3,
        dropout: float = 0.1,
    ):
        super().__init__()
        self.hidden_state_dim = hidden_state_dim

        # Deterministic transition
        layers: list[nn.Module] = []
        prev = state_dim + action_dim + hidden_state_dim
        for _ in range(num_layers):
            layers.extend([
                nn.Linear(prev, hidden_dim),
                nn.LayerNorm(hidden_dim),
                nn.GELU(),
                nn.Dropout(dropout),
            ])
            prev = hidden_dim
        self.deterministic = nn.Sequential(*layers)

        # Stochastic components: mean and log-variance of next state
        self.mean_head = nn.Linear(hidden_dim, hidden_state_dim)
        self.logvar_head = nn.Linear(hidden_dim, hidden_state_dim)

        # Cancer progression sub-model
        self.progression = nn.Sequential(
            nn.Linear(hidden_state_dim, 64),
            nn.GELU(),
            nn.Linear(64, hidden_state_dim),
        )

    def forward(
        self,
        state: torch.Tensor,
        action: torch.Tensor,
        hidden_state: torch.Tensor,
    ) -> dict[str, torch.Tensor]:
        """Predict next hidden state distribution.

        Args:
            state: (batch, state_dim) observable patient state.
            action: (batch, action_dim) screening action (one-hot).
            hidden_state: (batch, hidden_state_dim) current hidden state.

        Returns:
            Dict with next_state_mean, next_state_logvar, next_state_sample.
        """
        combined = torch.cat([state, action, hidden_state], dim=-1)
        h = self.deterministic(combined)

        # Natural cancer progression
        progression_delta = self.progression(hidden_state)

        mean = self.mean_head(h) + progression_delta
        logvar = self.logvar_head(h).clamp(-10, 2)

        # Reparameterization trick
        std = (0.5 * logvar).exp()
        eps = torch.randn_like(std)
        sample = mean + std * eps

        return {
            "next_state_mean": mean,
            "next_state_logvar": logvar,
            "next_state_sample": sample,
            "progression_delta": progression_delta,
        }
