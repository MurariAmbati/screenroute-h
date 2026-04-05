# made by murari ambati
"""Breast density estimator from imaging features.

Predicts BI-RADS breast density category (A-D) from mammographic features
or raw image embeddings, with volumetric density estimation.
"""

from __future__ import annotations

import torch
import torch.nn as nn
import torch.nn.functional as F


class DensityEstimator(nn.Module):
    """Breast density classification and volumetric estimation module.

    Takes either tabular features or image embeddings and predicts:
    - BI-RADS density category (A/B/C/D) as ordinal classification
    - Volumetric breast density percentage as regression
    - Dense tissue area in cm² as regression
    """

    def __init__(
        self,
        input_dim: int = 256,
        hidden_dim: int = 128,
        dropout: float = 0.15,
    ):
        super().__init__()
        self.encoder = nn.Sequential(
            nn.Linear(input_dim, hidden_dim),
            nn.BatchNorm1d(hidden_dim),
            nn.GELU(),
            nn.Dropout(dropout),
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.GELU(),
        )

        # Ordinal classification for BI-RADS density (A=1, B=2, C=3, D=4)
        # Using cumulative logits for ordinal regression
        self.density_logits = nn.Linear(hidden_dim // 2, 3)  # 3 thresholds for 4 classes

        # Volumetric density regression
        self.volumetric_head = nn.Sequential(
            nn.Linear(hidden_dim // 2, 16),
            nn.GELU(),
            nn.Linear(16, 1),
            nn.Sigmoid(),  # Output in [0, 1] as fraction
        )

        # Dense area regression (cm²)
        self.dense_area_head = nn.Sequential(
            nn.Linear(hidden_dim // 2, 16),
            nn.GELU(),
            nn.Linear(16, 1),
            nn.Softplus(),  # Non-negative
        )

    def forward(self, x: torch.Tensor) -> dict[str, torch.Tensor]:
        h = self.encoder(x)

        # Ordinal logits → cumulative probabilities
        cum_logits = self.density_logits(h)
        cum_probs = torch.sigmoid(cum_logits)

        # Convert cumulative to category probabilities
        # P(Y=1) = 1 - P(Y>1), P(Y=k) = P(Y>k-1) - P(Y>k)
        probs = torch.zeros(x.size(0), 4, device=x.device)
        probs[:, 0] = 1 - cum_probs[:, 0]
        probs[:, 1] = cum_probs[:, 0] - cum_probs[:, 1]
        probs[:, 2] = cum_probs[:, 1] - cum_probs[:, 2]
        probs[:, 3] = cum_probs[:, 2]

        return {
            "density_probs": probs,                          # (batch, 4)
            "density_category": probs.argmax(dim=-1) + 1,    # 1-4
            "volumetric_density": self.volumetric_head(h),   # (batch, 1)
            "dense_area_cm2": self.dense_area_head(h),       # (batch, 1)
        }
