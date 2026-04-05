# made by murari ambati
"""Causal effect estimators: IPW, AIPW, DML, and T-learner.

Implements multiple causal inference estimators for robustness
and cross-validation of causal effect estimates.
"""

from __future__ import annotations

import torch
import torch.nn as nn


class IPWEstimator(nn.Module):
    """Inverse Probability Weighting estimator for ATE.

    ATE = E[Y * T / e(W)] - E[Y * (1-T) / (1-e(W))]
    where e(W) = P(T=1 | W) is the propensity score.
    """

    def __init__(self, confounder_dim: int = 20, hidden_dim: int = 64):
        super().__init__()
        self.propensity_net = nn.Sequential(
            nn.Linear(confounder_dim, hidden_dim),
            nn.GELU(),
            nn.Linear(hidden_dim, 1),
            nn.Sigmoid(),
        )

    def forward(
        self,
        outcome: torch.Tensor,
        treatment: torch.Tensor,
        confounders: torch.Tensor,
    ) -> dict[str, torch.Tensor]:
        propensity = self.propensity_net(confounders).squeeze(-1)
        propensity = propensity.clamp(0.01, 0.99)  # Trimming for stability

        treatment = treatment.float().squeeze(-1)
        outcome = outcome.squeeze(-1)

        # IPW estimator
        treated = (outcome * treatment / propensity).mean()
        control = (outcome * (1 - treatment) / (1 - propensity)).mean()
        ate = treated - control

        return {"ate": ate, "propensity": propensity}


class AIPWEstimator(nn.Module):
    """Augmented IPW (Doubly Robust) estimator.

    Combines outcome regression with IPW for double robustness:
    consistent if either the propensity or outcome model is correct.
    """

    def __init__(self, confounder_dim: int = 20, hidden_dim: int = 64):
        super().__init__()
        self.propensity_net = nn.Sequential(
            nn.Linear(confounder_dim, hidden_dim),
            nn.GELU(),
            nn.Linear(hidden_dim, 1),
            nn.Sigmoid(),
        )
        self.outcome_net_treated = nn.Sequential(
            nn.Linear(confounder_dim, hidden_dim),
            nn.GELU(),
            nn.Linear(hidden_dim, 1),
        )
        self.outcome_net_control = nn.Sequential(
            nn.Linear(confounder_dim, hidden_dim),
            nn.GELU(),
            nn.Linear(hidden_dim, 1),
        )

    def forward(
        self,
        outcome: torch.Tensor,
        treatment: torch.Tensor,
        confounders: torch.Tensor,
    ) -> dict[str, torch.Tensor]:
        propensity = self.propensity_net(confounders).squeeze(-1).clamp(0.01, 0.99)
        mu1 = self.outcome_net_treated(confounders).squeeze(-1)
        mu0 = self.outcome_net_control(confounders).squeeze(-1)

        treatment = treatment.float().squeeze(-1)
        outcome = outcome.squeeze(-1)

        # AIPW scores
        score_1 = mu1 + treatment * (outcome - mu1) / propensity
        score_0 = mu0 + (1 - treatment) * (outcome - mu0) / (1 - propensity)
        ate = (score_1 - score_0).mean()

        return {
            "ate": ate,
            "propensity": propensity,
            "mu1": mu1,
            "mu0": mu0,
        }


class TLearner(nn.Module):
    """T-Learner: separate outcome models for treated and control groups."""

    def __init__(self, confounder_dim: int = 20, hidden_dim: int = 64):
        super().__init__()
        self.model_treated = nn.Sequential(
            nn.Linear(confounder_dim, hidden_dim),
            nn.GELU(),
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.GELU(),
            nn.Linear(hidden_dim // 2, 1),
        )
        self.model_control = nn.Sequential(
            nn.Linear(confounder_dim, hidden_dim),
            nn.GELU(),
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.GELU(),
            nn.Linear(hidden_dim // 2, 1),
        )

    def forward(self, confounders: torch.Tensor) -> dict[str, torch.Tensor]:
        mu1 = self.model_treated(confounders)
        mu0 = self.model_control(confounders)
        cate = mu1 - mu0
        return {"cate": cate, "mu1": mu1, "mu0": mu0}
