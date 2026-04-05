# made by murari ambati
"""Time-to-event prediction head using survival analysis.

Implements discrete-time survival models for predicting time until
cancer diagnosis, including censored observations.
"""

from __future__ import annotations

import torch
import torch.nn as nn


class TimeToEventHead(nn.Module):
    """Discrete-time survival analysis head.

    Uses the Nnet-survival approach: models discrete hazard function
    at pre-defined time intervals, handles right-censoring naturally.

    Time intervals: [0-12, 12-24, 24-36, 36-48, 48-60, 60-72, 72-84, 84-96, 96-108, 108-120] months
    """

    NUM_INTERVALS = 10
    INTERVAL_MONTHS = 12

    def __init__(self, input_dim: int = 256, hidden_dim: int = 64):
        super().__init__()

        self.hazard_net = nn.Sequential(
            nn.Linear(input_dim, hidden_dim),
            nn.GELU(),
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.GELU(),
            nn.Linear(hidden_dim // 2, self.NUM_INTERVALS),
            nn.Sigmoid(),  # Hazard rates in [0, 1]
        )

    def forward(self, x: torch.Tensor) -> dict[str, torch.Tensor]:
        """Predict discrete hazard function and derived quantities.

        Returns:
            Dict with hazard, survival, density (PMF), and median_survival.
        """
        hazard = self.hazard_net(x)  # (batch, NUM_INTERVALS)

        # Survival function: S(t) = Π_{k≤t} (1 - h_k)
        survival = torch.cumprod(1 - hazard, dim=-1)

        # Density (PMF): f(t) = h_t × S(t-1)
        survival_shifted = torch.cat([
            torch.ones(x.size(0), 1, device=x.device),
            survival[:, :-1],
        ], dim=-1)
        density = hazard * survival_shifted

        # Expected time to event (months)
        time_points = torch.arange(1, self.NUM_INTERVALS + 1, device=x.device).float() * self.INTERVAL_MONTHS
        expected_time = (density * time_points).sum(dim=-1, keepdim=True)

        return {
            "hazard": hazard,
            "survival": survival,
            "density": density,
            "expected_time_months": expected_time,
        }

    @staticmethod
    def nll_loss(
        hazard: torch.Tensor,
        event_time_interval: torch.Tensor,
        event_occurred: torch.Tensor,
    ) -> torch.Tensor:
        """Negative log-likelihood loss for discrete survival model.

        Args:
            hazard: (batch, NUM_INTERVALS) predicted hazard rates.
            event_time_interval: (batch,) interval index where event/censoring occurred.
            event_occurred: (batch,) 1 if event, 0 if censored.
        """
        batch_size = hazard.size(0)
        num_intervals = hazard.size(1)

        # Create masks for intervals before the event
        interval_range = torch.arange(num_intervals, device=hazard.device).unsqueeze(0)
        event_idx = event_time_interval.unsqueeze(1)

        # Survived intervals: k < event_time
        survived_mask = (interval_range < event_idx).float()
        # Event interval: k == event_time
        event_mask = (interval_range == event_idx).float() * event_occurred.unsqueeze(1)

        # Log-likelihood
        log_survival = survived_mask * torch.log(1 - hazard + 1e-10)
        log_event = event_mask * torch.log(hazard + 1e-10)

        nll = -(log_survival.sum(dim=-1) + log_event.sum(dim=-1))
        return nll.mean()
