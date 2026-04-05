# made by murari ambati
"""Interval cancer prediction head.

Predicts the probability of interval cancers — cancers diagnosed between
scheduled screening exams. These represent screening failures and are
critical for policy evaluation.
"""

from __future__ import annotations

import torch
import torch.nn as nn


class IntervalCancerHead(nn.Module):
    """Interval cancer risk prediction.

    An interval cancer occurs when cancer is diagnosed between scheduled
    screening mammograms. Key risk factors include:
    - High breast density (masks tumors)
    - Fast tumor growth rate
    - Long screening interval
    - Previous false-negative screening (missed cancer)

    This head predicts the probability of interval cancer given the
    patient state and the proposed screening interval.
    """

    def __init__(
        self,
        state_dim: int = 256,
        interval_embedding_dim: int = 16,
        hidden_dim: int = 64,
    ):
        super().__init__()
        # Embed the screening interval
        self.interval_embedding = nn.Sequential(
            nn.Linear(1, interval_embedding_dim),
            nn.GELU(),
        )

        combined = state_dim + interval_embedding_dim

        self.predictor = nn.Sequential(
            nn.Linear(combined, hidden_dim),
            nn.BatchNorm1d(hidden_dim),
            nn.GELU(),
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.GELU(),
        )

        # Output: interval cancer probability
        self.prob_head = nn.Sequential(nn.Linear(hidden_dim // 2, 1), nn.Sigmoid())

        # Output: estimated tumor size at detection (mm)
        self.size_head = nn.Sequential(nn.Linear(hidden_dim // 2, 1), nn.Softplus())

        # Output: estimated stage at delayed detection
        self.stage_head = nn.Sequential(nn.Linear(hidden_dim // 2, 5))  # Stages 0-IV

    def forward(
        self,
        state: torch.Tensor,
        interval_months: torch.Tensor,
    ) -> dict[str, torch.Tensor]:
        """Predict interval cancer risk.

        Args:
            state: (batch, state_dim) patient state.
            interval_months: (batch, 1) proposed screening interval.
        """
        interval_embed = self.interval_embedding(interval_months)
        combined = torch.cat([state, interval_embed], dim=-1)
        h = self.predictor(combined)

        return {
            "interval_cancer_prob": self.prob_head(h),
            "estimated_tumor_size_mm": self.size_head(h),
            "stage_distribution": torch.softmax(self.stage_head(h), dim=-1),
        }
