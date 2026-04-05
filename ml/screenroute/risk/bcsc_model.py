# made by murari ambati
"""BCSC (Breast Cancer Surveillance Consortium) 5-year risk model implementation.

Based on the BCSC Risk Calculator v2 which uses age, race/ethnicity, family history,
breast density (BI-RADS), prior biopsy, and BMI to estimate 5- and 10-year breast
cancer risk.

Reference:
    Tice JA, et al. "Using Clinical Factors and Mammographic Breast Density to Estimate
    Breast Cancer Risk." J Natl Cancer Inst. 2008;100(17):1224-1232.
"""

from __future__ import annotations

import torch
import torch.nn as nn


class BCSCRiskModel(nn.Module):
    """Neural network approximation of the BCSC 5-year risk model.

    Takes tabular patient features and outputs calibrated 5-year and 10-year
    invasive breast cancer risk probabilities.
    """

    INPUT_FEATURES = [
        "age",
        "race_ethnicity",        # encoded: 0=white, 1=black, 2=hispanic, 3=asian, 4=other
        "first_degree_relatives", # 0, 1, 2+
        "breast_density",        # BI-RADS: 1=A, 2=B, 3=C, 4=D
        "prior_biopsy",          # 0=no, 1=yes_benign, 2=yes_atypia
        "bmi",
        "age_at_menarche",
        "age_at_first_birth",
        "menopausal_status",     # 0=pre, 1=peri, 2=post
        "hrt_use",               # 0=never, 1=former, 2=current
    ]

    def __init__(
        self,
        input_dim: int = 10,
        hidden_dims: list[int] | None = None,
        dropout: float = 0.15,
    ):
        super().__init__()
        hidden_dims = hidden_dims or [128, 64, 32]

        layers: list[nn.Module] = []
        prev_dim = input_dim
        for h_dim in hidden_dims:
            layers.extend([
                nn.Linear(prev_dim, h_dim),
                nn.BatchNorm1d(h_dim),
                nn.GELU(),
                nn.Dropout(dropout),
            ])
            prev_dim = h_dim

        self.encoder = nn.Sequential(*layers)

        # Two output heads: 5-year and 10-year risk
        self.head_5y = nn.Sequential(
            nn.Linear(prev_dim, 16),
            nn.GELU(),
            nn.Linear(16, 1),
            nn.Sigmoid(),
        )
        self.head_10y = nn.Sequential(
            nn.Linear(prev_dim, 16),
            nn.GELU(),
            nn.Linear(16, 1),
            nn.Sigmoid(),
        )

    def forward(self, x: torch.Tensor) -> dict[str, torch.Tensor]:
        """Forward pass.

        Args:
            x: (batch, input_dim) tensor of patient features.

        Returns:
            Dict with 'risk_5y' and 'risk_10y' tensors, each (batch, 1).
        """
        h = self.encoder(x)
        return {
            "risk_5y": self.head_5y(h),
            "risk_10y": self.head_10y(h),
        }

    def predict_risk(self, x: torch.Tensor) -> dict[str, float]:
        """Single-patient risk inference (no grad)."""
        self.eval()
        with torch.no_grad():
            out = self.forward(x.unsqueeze(0))
        return {
            "risk_5y": out["risk_5y"].item(),
            "risk_10y": out["risk_10y"].item(),
        }
