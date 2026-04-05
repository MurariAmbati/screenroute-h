# made by murari ambati
"""Gail model (BCRAT) neural network approximation.

The Gail model estimates 5-year and lifetime risk of developing invasive breast
cancer. Uses age, age at menarche, age at first live birth, number of first-degree
relatives with breast cancer, number of prior biopsies, and race/ethnicity.

Reference:
    Gail MH, et al. "Projecting Individualized Probabilities of Developing Breast
    Cancer for White Females Who Are Being Examined Annually." J Natl Cancer Inst.
    1989;81(24):1879-1886.
"""

from __future__ import annotations

import torch
import torch.nn as nn


class GailRiskModel(nn.Module):
    """Neural approximation of the Gail/BCRAT breast cancer risk model."""

    INPUT_FEATURES = [
        "age",
        "age_at_menarche",
        "age_at_first_live_birth",
        "first_degree_relatives",
        "num_prior_biopsies",
        "atypical_hyperplasia",  # 0=no/unknown, 1=yes
        "race_ethnicity",
    ]

    def __init__(
        self,
        input_dim: int = 7,
        hidden_dims: list[int] | None = None,
        dropout: float = 0.1,
    ):
        super().__init__()
        hidden_dims = hidden_dims or [64, 32]

        layers: list[nn.Module] = []
        prev = input_dim
        for h in hidden_dims:
            layers.extend([
                nn.Linear(prev, h),
                nn.LayerNorm(h),
                nn.GELU(),
                nn.Dropout(dropout),
            ])
            prev = h

        self.encoder = nn.Sequential(*layers)
        self.head_5y = nn.Sequential(nn.Linear(prev, 1), nn.Sigmoid())
        self.head_lifetime = nn.Sequential(nn.Linear(prev, 1), nn.Sigmoid())

    def forward(self, x: torch.Tensor) -> dict[str, torch.Tensor]:
        h = self.encoder(x)
        return {
            "risk_5y": self.head_5y(h),
            "risk_lifetime": self.head_lifetime(h),
        }
