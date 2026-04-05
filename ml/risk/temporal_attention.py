# made by murari ambati
"""
Temporal attention model for longitudinal screening data.

Processes sequences of screening episodes, risk assessments, and clinical
events to learn temporal patterns for dynamic risk prediction.
"""

from __future__ import annotations

import math

import torch
import torch.nn as nn
import torch.nn.functional as F


class PositionalEncoding(nn.Module):
    """Sinusoidal position encoding with support for irregular time intervals."""

    def __init__(self, d_model: int, max_len: int = 500, learnable: bool = False):
        super().__init__()
        if learnable:
            self.pe = nn.Parameter(torch.randn(1, max_len, d_model) * 0.02)
        else:
            pe = torch.zeros(max_len, d_model)
            position = torch.arange(0, max_len, dtype=torch.float).unsqueeze(1)
            div_term = torch.exp(
                torch.arange(0, d_model, 2).float() * (-math.log(10000.0) / d_model)
            )
            pe[:, 0::2] = torch.sin(position * div_term)
            pe[:, 1::2] = torch.cos(position * div_term)
            self.register_buffer("pe", pe.unsqueeze(0))

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return x + self.pe[:, : x.size(1)]


class TimeAwareEmbedding(nn.Module):
    """Encode irregular time intervals between screening events."""

    def __init__(self, d_model: int):
        super().__init__()
        self.time_proj = nn.Sequential(
            nn.Linear(1, d_model),
            nn.GELU(),
            nn.Linear(d_model, d_model),
        )

    def forward(self, time_deltas: torch.Tensor) -> torch.Tensor:
        return self.time_proj(time_deltas.unsqueeze(-1))


class ScreeningEventEncoder(nn.Module):
    """
    Encode individual screening events into dense representations.
    
    Each event includes: modality, result (BI-RADS), density, findings,
    risk scores, age at screening, and time since last screening.
    """

    def __init__(
        self,
        n_modalities: int = 5,
        n_birads: int = 7,
        n_density: int = 4,
        continuous_dim: int = 12,
        d_model: int = 128,
    ):
        super().__init__()
        self.modality_embed = nn.Embedding(n_modalities, 16)
        self.birads_embed = nn.Embedding(n_birads, 16)
        self.density_embed = nn.Embedding(n_density, 8)

        cat_dim = 16 + 16 + 8 + continuous_dim
        self.projection = nn.Sequential(
            nn.Linear(cat_dim, d_model),
            nn.LayerNorm(d_model),
            nn.GELU(),
        )

    def forward(
        self,
        modality: torch.Tensor,     # (B, T) int
        birads: torch.Tensor,       # (B, T) int
        density: torch.Tensor,      # (B, T) int
        continuous: torch.Tensor,   # (B, T, continuous_dim)
    ) -> torch.Tensor:
        m = self.modality_embed(modality)
        b = self.birads_embed(birads)
        d = self.density_embed(density)
        x = torch.cat([m, b, d, continuous], dim=-1)
        return self.projection(x)


class TemporalScreeningTransformer(nn.Module):
    """
    Transformer model for longitudinal screening history.
    
    Processes a sequence of screening events with irregular time intervals,
    using time-aware positional encoding and causal attention masking.
    Outputs dynamic risk predictions at each time step.
    """

    def __init__(
        self,
        d_model: int = 128,
        n_heads: int = 8,
        n_layers: int = 4,
        dim_ff: int = 512,
        dropout: float = 0.1,
        max_seq_len: int = 50,
        n_risk_outputs: int = 3,
    ):
        super().__init__()
        self.d_model = d_model

        self.event_encoder = ScreeningEventEncoder(d_model=d_model)
        self.time_embed = TimeAwareEmbedding(d_model)
        self.pos_encoding = PositionalEncoding(d_model, max_seq_len)

        encoder_layer = nn.TransformerEncoderLayer(
            d_model=d_model,
            nhead=n_heads,
            dim_feedforward=dim_ff,
            dropout=dropout,
            batch_first=True,
            activation="gelu",
        )
        self.transformer = nn.TransformerEncoder(encoder_layer, num_layers=n_layers)

        self.risk_head = nn.Sequential(
            nn.Linear(d_model, 64),
            nn.GELU(),
            nn.Dropout(dropout),
            nn.Linear(64, n_risk_outputs),
            nn.Sigmoid(),
        )

        self.next_event_head = nn.Sequential(
            nn.Linear(d_model, 64),
            nn.GELU(),
            nn.Linear(64, 5),  # Predict modality, interval, density change, birads, recall
        )

        self.uncertainty_head = nn.Sequential(
            nn.Linear(d_model, 32),
            nn.GELU(),
            nn.Linear(32, n_risk_outputs),
            nn.Softplus(),
        )

    def forward(
        self,
        modality: torch.Tensor,
        birads: torch.Tensor,
        density: torch.Tensor,
        continuous: torch.Tensor,
        time_deltas: torch.Tensor,
        padding_mask: torch.Tensor | None = None,
    ) -> dict[str, torch.Tensor]:
        event_embeds = self.event_encoder(modality, birads, density, continuous)
        time_embeds = self.time_embed(time_deltas)
        x = self.pos_encoding(event_embeds + time_embeds)

        # Causal mask: each position can only attend to current and past events
        seq_len = x.size(1)
        causal_mask = torch.triu(
            torch.ones(seq_len, seq_len, device=x.device, dtype=torch.bool), diagonal=1
        )

        h = self.transformer(x, mask=causal_mask, src_key_padding_mask=padding_mask)

        risk_predictions = self.risk_head(h)
        next_event_pred = self.next_event_head(h)
        uncertainty = self.uncertainty_head(h)

        return {
            "risk_predictions": risk_predictions,       # (B, T, n_risk_outputs)
            "risk_uncertainty": uncertainty,             # (B, T, n_risk_outputs)
            "next_event_predictions": next_event_pred,  # (B, T, 5)
            "hidden_states": h,                         # (B, T, d_model)
        }

    def predict_at_time(
        self,
        hidden_state: torch.Tensor,
        target_time_delta: float,
    ) -> dict[str, torch.Tensor]:
        """Predict risk at a specific future time point."""
        time_embed = self.time_embed(
            torch.tensor([[target_time_delta]], device=hidden_state.device)
        )
        future_repr = hidden_state[:, -1:] + time_embed
        risk = self.risk_head(future_repr)
        uncertainty = self.uncertainty_head(future_repr)
        return {"risk": risk, "uncertainty": uncertainty}


class LongitudinalLoss(nn.Module):
    """Combined loss for temporal screening model."""

    def __init__(self, alpha_risk: float = 1.0, alpha_event: float = 0.5, alpha_unc: float = 0.3):
        super().__init__()
        self.alpha_risk = alpha_risk
        self.alpha_event = alpha_event
        self.alpha_unc = alpha_unc

    def forward(
        self,
        predictions: dict[str, torch.Tensor],
        risk_targets: torch.Tensor,
        event_targets: torch.Tensor,
        mask: torch.Tensor,
    ) -> dict[str, torch.Tensor]:
        risk_loss = F.binary_cross_entropy(
            predictions["risk_predictions"] * mask.unsqueeze(-1),
            risk_targets * mask.unsqueeze(-1),
        )

        event_loss = F.mse_loss(
            predictions["next_event_predictions"] * mask.unsqueeze(-1),
            event_targets * mask.unsqueeze(-1),
        )

        # Gaussian NLL for uncertainty calibration
        mu = predictions["risk_predictions"]
        sigma = predictions["risk_uncertainty"]
        nll = 0.5 * (torch.log(sigma + 1e-6) + (risk_targets - mu) ** 2 / (sigma + 1e-6))
        unc_loss = (nll * mask.unsqueeze(-1)).mean()

        total = self.alpha_risk * risk_loss + self.alpha_event * event_loss + self.alpha_unc * unc_loss
        return {
            "total": total,
            "risk_loss": risk_loss,
            "event_loss": event_loss,
            "uncertainty_loss": unc_loss,
        }
