# made by murari ambati
"""Screening history encoder using a temporal transformer.

Encodes a variable-length sequence of screening episodes into a fixed-size
state representation capturing temporal patterns, trends, and clinical context.
"""

from __future__ import annotations

import math

import torch
import torch.nn as nn


class PositionalEncoding(nn.Module):
    """Sinusoidal positional encoding for temporal sequences."""

    def __init__(self, d_model: int, max_len: int = 200):
        super().__init__()
        pe = torch.zeros(max_len, d_model)
        position = torch.arange(0, max_len, dtype=torch.float).unsqueeze(1)
        div_term = torch.exp(torch.arange(0, d_model, 2).float() * (-math.log(10000.0) / d_model))
        pe[:, 0::2] = torch.sin(position * div_term)
        pe[:, 1::2] = torch.cos(position * div_term)
        self.register_buffer("pe", pe.unsqueeze(0))

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return x + self.pe[:, : x.size(1)]


class ScreeningHistoryEncoder(nn.Module):
    """Transformer-based encoder for screening episode sequences.

    Each screening episode is represented as a feature vector containing:
    - Temporal features (age at screening, inter-screening interval)
    - Imaging features (BI-RADS, density category, lesion count)
    - Outcome features (biopsy result, cancer detected)
    - Modality features (mammogram, MRI, ultrasound)

    The encoder produces a fixed-size representation that captures the full
    screening trajectory for use in downstream policy and risk models.
    """

    EPISODE_FEATURES = [
        "age_at_screening",
        "months_since_last_screen",
        "modality",            # 0=mammo, 1=MRI, 2=US, 3=tomosynthesis
        "birads_score",        # 0-6
        "density_category",    # 1-4 (A-D)
        "num_findings",
        "largest_finding_mm",
        "biopsy_performed",    # 0/1
        "biopsy_result",       # 0=benign, 1=atypia, 2=DCIS, 3=invasive
        "recall_status",       # 0=routine, 1=short_interval, 2=recall, 3=known_cancer
    ]

    def __init__(
        self,
        episode_dim: int = 10,
        d_model: int = 128,
        nhead: int = 4,
        num_layers: int = 3,
        dim_feedforward: int = 256,
        dropout: float = 0.1,
        max_episodes: int = 50,
    ):
        super().__init__()
        self.episode_projection = nn.Sequential(
            nn.Linear(episode_dim, d_model),
            nn.GELU(),
            nn.LayerNorm(d_model),
        )
        self.pos_encoding = PositionalEncoding(d_model, max_len=max_episodes)

        encoder_layer = nn.TransformerEncoderLayer(
            d_model=d_model,
            nhead=nhead,
            dim_feedforward=dim_feedforward,
            dropout=dropout,
            activation="gelu",
            batch_first=True,
        )
        self.transformer = nn.TransformerEncoder(encoder_layer, num_layers=num_layers)

        # CLS token for sequence-level representation
        self.cls_token = nn.Parameter(torch.randn(1, 1, d_model))
        self.output_dim = d_model

    def forward(
        self,
        episodes: torch.Tensor,
        mask: torch.Tensor | None = None,
    ) -> torch.Tensor:
        """Encode screening history.

        Args:
            episodes: (batch, seq_len, episode_dim) tensor of episodes.
            mask: (batch, seq_len) boolean mask, True for padded positions.

        Returns:
            (batch, d_model) fixed-size state representation.
        """
        batch_size = episodes.size(0)

        x = self.episode_projection(episodes)
        x = self.pos_encoding(x)

        # Prepend CLS token
        cls_tokens = self.cls_token.expand(batch_size, -1, -1)
        x = torch.cat([cls_tokens, x], dim=1)

        if mask is not None:
            cls_mask = torch.zeros(batch_size, 1, dtype=torch.bool, device=mask.device)
            mask = torch.cat([cls_mask, mask], dim=1)

        x = self.transformer(x, src_key_padding_mask=mask)

        # Return CLS token representation
        return x[:, 0, :]
