# made by murari ambati
"""State aggregator that combines all state sub-modules into a unified patient state.

Merges outputs from:
- Screening history encoder (temporal transformer)
- Risk model outputs (BCSC, Gail, TC, ensemble)
- Density estimator
- Temporal feature extractor
- Population context features

into a single fixed-size patient state vector for downstream policy and world models.
"""

from __future__ import annotations

import torch
import torch.nn as nn


class StateAggregator(nn.Module):
    """Aggregates heterogeneous patient features into a unified state vector.

    This is the central state representation used by:
    - Policy network (to select screening actions)
    - World model (as initial belief state)
    - Benefit-harm analysis (to compute frontiers)
    """

    def __init__(
        self,
        history_dim: int = 128,       # From ScreeningHistoryEncoder
        risk_dim: int = 10,            # From ensemble risk (7 raw + 3 disagreement)
        density_dim: int = 6,          # From DensityEstimator (4 probs + vol + area)
        temporal_dim: int = 32,        # From TemporalFeatureExtractor
        population_dim: int = 8,       # County-level: incidence, mortality, screening_rate, etc.
        output_dim: int = 256,
        dropout: float = 0.1,
    ):
        super().__init__()
        total_input = history_dim + risk_dim + density_dim + temporal_dim + population_dim

        self.aggregator = nn.Sequential(
            nn.Linear(total_input, output_dim),
            nn.LayerNorm(output_dim),
            nn.GELU(),
            nn.Dropout(dropout),
            nn.Linear(output_dim, output_dim),
            nn.LayerNorm(output_dim),
            nn.GELU(),
        )

        # Attention-based feature importance
        self.feature_attention = nn.Sequential(
            nn.Linear(total_input, total_input),
            nn.Sigmoid(),
        )

        self.output_dim = output_dim

    def forward(
        self,
        history_state: torch.Tensor,
        risk_features: torch.Tensor,
        density_features: torch.Tensor,
        temporal_features: torch.Tensor,
        population_features: torch.Tensor,
    ) -> dict[str, torch.Tensor]:
        """Aggregate all feature groups into unified state.

        Returns:
            Dict with 'state' (batch, output_dim) and 'attention_weights' (batch, input_dim).
        """
        combined = torch.cat([
            history_state,
            risk_features,
            density_features,
            temporal_features,
            population_features,
        ], dim=-1)

        # Apply feature-level attention gating
        attention = self.feature_attention(combined)
        gated = combined * attention

        state = self.aggregator(gated)

        return {
            "state": state,
            "attention_weights": attention,
        }
