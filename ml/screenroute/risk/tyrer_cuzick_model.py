# made by murari ambati
"""Tyrer-Cuzick (IBIS) model neural approximation.

Incorporates detailed family history (second-degree relatives, bilateral cancer),
hormonal factors, and BRCA mutation probability for comprehensive risk estimation.

Reference:
    Tyrer J, Duffy SW, Cuzick J. "A breast cancer prediction model incorporating
    familial and personal risk factors." Stat Med. 2004;23(7):1111-1130.
"""

from __future__ import annotations

import torch
import torch.nn as nn


class TyrerCuzickModel(nn.Module):
    """Neural approximation of the Tyrer-Cuzick/IBIS risk model.

    This model is more complex than BCSC/Gail because it accounts for:
    - Detailed family pedigree (1st and 2nd degree relatives)
    - Hormonal exposure (HRT, menopause, parity)
    - BRCA mutation carrier probability
    - Atypical hyperplasia / LCIS
    """

    INPUT_FEATURES = [
        "age",
        "bmi",
        "age_at_menarche",
        "age_at_first_birth",
        "menopausal_status",
        "hrt_use",
        "hrt_type",              # 0=none, 1=estrogen_only, 2=combined
        "hrt_duration_years",
        "first_degree_count",
        "second_degree_count",
        "youngest_relative_dx_age",
        "bilateral_family",      # 0/1
        "ovarian_cancer_family", # 0/1
        "prior_biopsy_count",
        "atypical_hyperplasia",  # 0/1
        "lcis",                  # 0/1
        "brca_tested",           # 0/1
        "brca_status",           # 0=neg/unknown, 1=BRCA1, 2=BRCA2
        "breast_density",        # BI-RADS 1-4
    ]

    def __init__(
        self,
        input_dim: int = 19,
        hidden_dims: list[int] | None = None,
        dropout: float = 0.15,
    ):
        super().__init__()
        hidden_dims = hidden_dims or [128, 96, 64, 32]

        layers: list[nn.Module] = []
        prev = input_dim
        for h in hidden_dims:
            layers.extend([
                nn.Linear(prev, h),
                nn.BatchNorm1d(h),
                nn.GELU(),
                nn.Dropout(dropout),
            ])
            prev = h

        self.encoder = nn.Sequential(*layers)

        self.head_10y = nn.Sequential(nn.Linear(prev, 16), nn.GELU(), nn.Linear(16, 1), nn.Sigmoid())
        self.head_lifetime = nn.Sequential(nn.Linear(prev, 16), nn.GELU(), nn.Linear(16, 1), nn.Sigmoid())
        self.head_brca_prob = nn.Sequential(nn.Linear(prev, 16), nn.GELU(), nn.Linear(16, 1), nn.Sigmoid())

    def forward(self, x: torch.Tensor) -> dict[str, torch.Tensor]:
        h = self.encoder(x)
        return {
            "risk_10y": self.head_10y(h),
            "risk_lifetime": self.head_lifetime(h),
            "brca_carrier_prob": self.head_brca_prob(h),
        }
