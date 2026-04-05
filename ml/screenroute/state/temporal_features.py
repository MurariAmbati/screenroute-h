# made by murari ambati
"""Temporal feature extraction for screening sequences.

Computes time-aware features from screening episode timelines including
inter-screening intervals, acceleration/deceleration patterns, and
change-point detection.
"""

from __future__ import annotations

import torch
import torch.nn as nn


class TemporalFeatureExtractor(nn.Module):
    """Extracts temporal features from a screening timeline.

    Computes:
    - Inter-screening interval statistics (mean, std, trend)
    - BI-RADS trajectory features (trend, velocity, acceleration)
    - Density change trajectory
    - Time-since-last features with exponential decay weighting
    """

    def __init__(self, max_episodes: int = 50, output_dim: int = 32):
        super().__init__()
        self.max_episodes = max_episodes
        self.output_dim = output_dim

        # Learnable exponential decay for recency weighting
        self.decay_rate = nn.Parameter(torch.tensor(0.1))

        # Project raw temporal stats to output dimension
        # Raw features: 12 (interval stats + birads trajectory + density trajectory + recency)
        self.projection = nn.Sequential(
            nn.Linear(12, output_dim),
            nn.GELU(),
            nn.LayerNorm(output_dim),
        )

    def _interval_features(self, ages: torch.Tensor, mask: torch.Tensor) -> torch.Tensor:
        """Compute inter-screening interval statistics."""
        batch_size = ages.size(0)
        intervals = ages[:, 1:] - ages[:, :-1]
        interval_mask = mask[:, 1:] & mask[:, :-1]

        # Masked mean and std of intervals
        masked_intervals = intervals * interval_mask.float()
        counts = interval_mask.float().sum(dim=1, keepdim=True).clamp(min=1)
        mean_interval = masked_intervals.sum(dim=1, keepdim=True) / counts
        var_interval = ((masked_intervals - mean_interval) ** 2 * interval_mask.float()).sum(dim=1, keepdim=True) / counts
        std_interval = var_interval.sqrt()

        # Interval trend (is the screening getting more or less frequent?)
        # Simple linear regression slope on intervals
        n = counts.squeeze(-1)
        x = torch.arange(intervals.size(1), device=ages.device, dtype=torch.float).unsqueeze(0).expand(batch_size, -1)
        x_masked = x * interval_mask.float()
        x_mean = x_masked.sum(dim=1, keepdim=True) / counts
        cov = ((x_masked - x_mean) * (masked_intervals - mean_interval)).sum(dim=1, keepdim=True) / counts
        x_var = ((x_masked - x_mean) ** 2).sum(dim=1, keepdim=True) / counts
        trend = cov / x_var.clamp(min=1e-8)

        return torch.cat([mean_interval, std_interval, trend], dim=-1)

    def _trajectory_features(
        self, values: torch.Tensor, mask: torch.Tensor
    ) -> torch.Tensor:
        """Compute trajectory features (mean, velocity, acceleration) for a value sequence."""
        masked_values = values * mask.float()
        counts = mask.float().sum(dim=1, keepdim=True).clamp(min=1)
        mean_val = masked_values.sum(dim=1, keepdim=True) / counts

        # Velocity (first differences)
        diffs = values[:, 1:] - values[:, :-1]
        diff_mask = mask[:, 1:] & mask[:, :-1]
        diff_counts = diff_mask.float().sum(dim=1, keepdim=True).clamp(min=1)
        mean_vel = (diffs * diff_mask.float()).sum(dim=1, keepdim=True) / diff_counts

        # Acceleration (second differences)
        accel = diffs[:, 1:] - diffs[:, :-1]
        accel_mask = diff_mask[:, 1:] & diff_mask[:, :-1]
        accel_counts = accel_mask.float().sum(dim=1, keepdim=True).clamp(min=1)
        mean_accel = (accel * accel_mask.float()).sum(dim=1, keepdim=True) / accel_counts

        return torch.cat([mean_val, mean_vel, mean_accel], dim=-1)

    def forward(
        self,
        ages: torch.Tensor,           # (batch, seq)
        birads: torch.Tensor,         # (batch, seq)
        density: torch.Tensor,        # (batch, seq)
        mask: torch.Tensor,           # (batch, seq) boolean, True = valid
    ) -> torch.Tensor:
        """Extract temporal features.

        Returns:
            (batch, output_dim) temporal feature tensor.
        """
        interval_feats = self._interval_features(ages, mask)          # (batch, 3)
        birads_feats = self._trajectory_features(birads, mask)        # (batch, 3)
        density_feats = self._trajectory_features(density, mask)      # (batch, 3)

        # Recency features
        last_idx = mask.float().sum(dim=1, keepdim=True) - 1
        last_idx = last_idx.clamp(min=0).long()
        last_age = ages.gather(1, last_idx)
        last_birads = birads.gather(1, last_idx)
        last_density = density.gather(1, last_idx)
        recency = torch.cat([last_age, last_birads, last_density], dim=-1)  # (batch, 3)

        raw = torch.cat([interval_feats, birads_feats, density_feats, recency], dim=-1)
        return self.projection(raw)
