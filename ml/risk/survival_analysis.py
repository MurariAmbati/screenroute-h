# made by murari ambati
"""
Survival analysis models for time-to-event breast cancer risk prediction.

Implements Cox-PH deep learning (DeepSurv), discrete-time survival models,
and competing risks via Fine-Gray sub-distribution hazards.
"""

from __future__ import annotations

import math

import torch
import torch.nn as nn
import torch.nn.functional as F


class DeepSurvModel(nn.Module):
    """
    DeepSurv: Cox proportional hazards deep neural network.
    
    Learns a non-linear risk function h(x) where the hazard is 
    λ(t|x) = λ₀(t) · exp(h(x)). Trained via partial likelihood loss.
    """

    def __init__(
        self,
        input_dim: int = 64,
        hidden_dims: list[int] | None = None,
        dropout: float = 0.3,
        use_batch_norm: bool = True,
    ):
        super().__init__()
        if hidden_dims is None:
            hidden_dims = [128, 64, 32]

        layers = []
        prev_dim = input_dim
        for dim in hidden_dims:
            layers.append(nn.Linear(prev_dim, dim))
            if use_batch_norm:
                layers.append(nn.BatchNorm1d(dim))
            layers.append(nn.SELU())
            layers.append(nn.AlphaDropout(dropout))
            prev_dim = dim

        layers.append(nn.Linear(prev_dim, 1))
        self.net = nn.Sequential(*layers)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.net(x)


class DiscreteTimeSurvivalModel(nn.Module):
    """
    Nnet-survival: discrete-time survival using multi-task logistic regression.
    
    Predicts conditional hazard probabilities h(t|x) for each discrete time
    interval, allowing flexible baseline hazard shapes.
    """

    def __init__(
        self,
        input_dim: int = 64,
        n_intervals: int = 20,
        hidden_dims: list[int] | None = None,
        dropout: float = 0.2,
    ):
        super().__init__()
        if hidden_dims is None:
            hidden_dims = [128, 64]

        self.n_intervals = n_intervals

        layers = []
        prev_dim = input_dim
        for dim in hidden_dims:
            layers.append(nn.Linear(prev_dim, dim))
            layers.append(nn.ReLU())
            layers.append(nn.Dropout(dropout))
            prev_dim = dim

        self.backbone = nn.Sequential(*layers)
        self.hazard_head = nn.Linear(prev_dim, n_intervals)

    def forward(self, x: torch.Tensor) -> dict[str, torch.Tensor]:
        features = self.backbone(x)
        hazards = torch.sigmoid(self.hazard_head(features))

        # S(t) = ∏_{k≤t} (1 - h_k)
        survival = torch.cumprod(1 - hazards, dim=1)
        # f(t) = h(t) * S(t-1)
        survival_shifted = torch.cat(
            [torch.ones(x.size(0), 1, device=x.device), survival[:, :-1]], dim=1
        )
        density = hazards * survival_shifted

        return {
            "hazards": hazards,
            "survival": survival,
            "density": density,
        }


class CompetingRisksModel(nn.Module):
    """
    Fine-Gray sub-distribution hazards model for competing risks.
    
    Models breast cancer diagnosis as the event of interest with
    death from other causes as a competing event.
    """

    def __init__(
        self,
        input_dim: int = 64,
        n_events: int = 3,  # breast cancer, other cancer, death from other causes
        n_intervals: int = 20,
        hidden_dim: int = 128,
    ):
        super().__init__()
        self.n_events = n_events
        self.n_intervals = n_intervals

        self.shared = nn.Sequential(
            nn.Linear(input_dim, hidden_dim),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.ReLU(),
        )

        self.event_heads = nn.ModuleList([
            nn.Sequential(
                nn.Linear(hidden_dim // 2, 64),
                nn.ReLU(),
                nn.Linear(64, n_intervals),
            )
            for _ in range(n_events)
        ])

    def forward(self, x: torch.Tensor) -> dict[str, torch.Tensor]:
        shared = self.shared(x)

        cause_specific_hazards = []
        for head in self.event_heads:
            h = torch.sigmoid(head(shared))
            cause_specific_hazards.append(h)

        hazards = torch.stack(cause_specific_hazards, dim=1)  # (B, E, T)

        # Overall survival
        total_hazard = hazards.sum(dim=1)  # (B, T)
        overall_survival = torch.cumprod(1 - total_hazard, dim=1)

        # Cumulative incidence functions (CIF)
        cifs = []
        for e in range(self.n_events):
            surv_shifted = torch.cat(
                [torch.ones(x.size(0), 1, device=x.device), overall_survival[:, :-1]], dim=1
            )
            cif_e = torch.cumsum(hazards[:, e] * surv_shifted, dim=1)
            cifs.append(cif_e)

        return {
            "cause_specific_hazards": hazards,
            "overall_survival": overall_survival,
            "cumulative_incidence": torch.stack(cifs, dim=1),
        }


def cox_partial_likelihood_loss(
    risk_scores: torch.Tensor,
    events: torch.Tensor,
    times: torch.Tensor,
) -> torch.Tensor:
    """
    Negative partial log-likelihood for Cox PH model.
    """
    sorted_indices = torch.argsort(times, descending=True)
    risk_scores = risk_scores[sorted_indices].squeeze()
    events = events[sorted_indices]

    log_risk = risk_scores - torch.max(risk_scores)
    exp_risk = torch.exp(log_risk)
    log_cumsum = torch.log(torch.cumsum(exp_risk, dim=0))

    uncensored_loss = -(log_risk - log_cumsum) * events
    return uncensored_loss.sum() / (events.sum() + 1e-8)


def discrete_survival_loss(
    hazards: torch.Tensor,
    events: torch.Tensor,
    interval_idx: torch.Tensor,
) -> torch.Tensor:
    """
    Negative log-likelihood for discrete-time survival model.
    """
    batch_size = hazards.size(0)
    n_intervals = hazards.size(1)

    device = hazards.device
    mask = torch.arange(n_intervals, device=device).unsqueeze(0) <= interval_idx.unsqueeze(1)

    # For uncensored: log(h_k) at event time + sum log(1-h_j) for j < k
    # For censored: sum log(1-h_j) for all observed intervals
    log_h = torch.log(hazards + 1e-7)
    log_1_minus_h = torch.log(1 - hazards + 1e-7)

    # Event contribution
    event_contrib = events * log_h[torch.arange(batch_size), interval_idx.long()]
    # Survival contribution
    surv_contrib = (log_1_minus_h * mask.float()).sum(dim=1)
    # Subtract the event interval from survival for uncensored
    surv_contrib -= events * log_1_minus_h[torch.arange(batch_size), interval_idx.long()]

    return -(event_contrib + surv_contrib).mean()
