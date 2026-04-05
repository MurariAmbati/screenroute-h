# made by murari ambati
"""Overdiagnosis estimation head.

Estimates the probability that a detected cancer is an overdiagnosis —
a tumor that would never have become clinically significant during the
patient's lifetime.
"""

from __future__ import annotations

import torch
import torch.nn as nn


class OverdiagnosisHead(nn.Module):
    """Overdiagnosis probability estimator.

    Overdiagnosis is the detection of cancers (especially DCIS) that would
    not have caused symptoms or death during the patient's lifetime.

    Factors influencing overdiagnosis:
    - Patient age (older → higher overdiagnosis risk)
    - Tumor type (DCIS vs invasive)
    - Tumor grade (low-grade DCIS highly likely to be overdiagnosed)
    - Life expectancy
    - Competing mortality risks
    """

    def __init__(self, state_dim: int = 256, hidden_dim: int = 64):
        super().__init__()

        self.predictor = nn.Sequential(
            nn.Linear(state_dim, hidden_dim),
            nn.GELU(),
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.GELU(),
        )

        # Overdiagnosis probability
        self.overdiag_prob = nn.Sequential(nn.Linear(hidden_dim // 2, 1), nn.Sigmoid())

        # DCIS-specific overdiagnosis (higher base rate)
        self.dcis_overdiag = nn.Sequential(nn.Linear(hidden_dim // 2, 1), nn.Sigmoid())

        # Number Needed to Screen (NNS) to detect one "true" cancer
        self.nns_head = nn.Sequential(nn.Linear(hidden_dim // 2, 1), nn.Softplus())

    def forward(self, state: torch.Tensor) -> dict[str, torch.Tensor]:
        h = self.predictor(state)
        return {
            "overdiagnosis_probability": self.overdiag_prob(h),
            "dcis_overdiagnosis_probability": self.dcis_overdiag(h),
            "number_needed_to_screen": self.nns_head(h) + 1,  # Minimum NNS is 1
        }
