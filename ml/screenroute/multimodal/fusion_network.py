# made by murari ambati
"""Multimodal Fusion Network for breast cancer risk prediction.

Fuses imaging (mammography), clinical tabular, genomic, and temporal
screening history into a unified risk representation using cross-modal
attention and gated fusion.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from enum import Enum
from typing import Any

import torch
import torch.nn as nn
import torch.nn.functional as F


class ModalityType(str, Enum):
    IMAGING = "imaging"
    CLINICAL = "clinical"
    GENOMIC = "genomic"
    TEMPORAL = "temporal"
    RADIOLOGY_NLP = "radiology_nlp"


@dataclass
class ModalityConfig:
    name: ModalityType
    input_dim: int
    hidden_dim: int = 256
    enabled: bool = True
    dropout: float = 0.1


class CrossModalAttention(nn.Module):
    """Bi-directional cross-attention between two modality embeddings."""

    def __init__(self, dim: int, n_heads: int = 8, dropout: float = 0.1):
        super().__init__()
        self.n_heads = n_heads
        self.head_dim = dim // n_heads
        self.scale = self.head_dim ** -0.5

        self.q_proj = nn.Linear(dim, dim)
        self.k_proj = nn.Linear(dim, dim)
        self.v_proj = nn.Linear(dim, dim)
        self.out_proj = nn.Linear(dim, dim)
        self.dropout = nn.Dropout(dropout)
        self.norm1 = nn.LayerNorm(dim)
        self.norm2 = nn.LayerNorm(dim)

    def forward(
        self, query: torch.Tensor, context: torch.Tensor
    ) -> torch.Tensor:
        B = query.size(0)

        q = self.q_proj(self.norm1(query))
        k = self.k_proj(self.norm2(context))
        v = self.v_proj(context)

        q = q.view(B, -1, self.n_heads, self.head_dim).transpose(1, 2)
        k = k.view(B, -1, self.n_heads, self.head_dim).transpose(1, 2)
        v = v.view(B, -1, self.n_heads, self.head_dim).transpose(1, 2)

        attn = (q @ k.transpose(-2, -1)) * self.scale
        attn = F.softmax(attn, dim=-1)
        attn = self.dropout(attn)

        out = (attn @ v).transpose(1, 2).contiguous().view(B, -1, self.n_heads * self.head_dim)
        return self.out_proj(out) + query


class GatedFusion(nn.Module):
    """Gated multimodal fusion: learns to weight modality contributions."""

    def __init__(self, n_modalities: int, dim: int):
        super().__init__()
        self.gate = nn.Sequential(
            nn.Linear(n_modalities * dim, n_modalities),
            nn.Sigmoid(),
        )
        self.proj = nn.Linear(n_modalities * dim, dim)
        self.norm = nn.LayerNorm(dim)

    def forward(self, modality_embeddings: list[torch.Tensor]) -> torch.Tensor:
        concat = torch.cat(modality_embeddings, dim=-1)
        gates = self.gate(concat)  # (B, n_modalities)
        weighted = sum(
            gates[:, i : i + 1] * emb
            for i, emb in enumerate(modality_embeddings)
        )
        return self.norm(self.proj(concat) + weighted)


class ImagingEncoder(nn.Module):
    """Encode mammography features from a pretrained backbone."""

    def __init__(self, input_dim: int = 2048, hidden_dim: int = 256):
        super().__init__()
        self.proj = nn.Sequential(
            nn.Linear(input_dim, 512),
            nn.GELU(),
            nn.Dropout(0.1),
            nn.Linear(512, hidden_dim),
            nn.LayerNorm(hidden_dim),
        )
        self.view_attention = nn.MultiheadAttention(
            hidden_dim, num_heads=4, batch_first=True
        )

    def forward(self, imaging_features: torch.Tensor) -> torch.Tensor:
        # imaging_features: (B, n_views, input_dim)
        x = self.proj(imaging_features)
        x, _ = self.view_attention(x, x, x)
        return x.mean(dim=1, keepdim=True)  # (B, 1, hidden_dim)


class ClinicalEncoder(nn.Module):
    """Encode tabular clinical risk factors."""

    def __init__(self, input_dim: int = 32, hidden_dim: int = 256):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(input_dim, 128),
            nn.GELU(),
            nn.BatchNorm1d(128),
            nn.Dropout(0.15),
            nn.Linear(128, hidden_dim),
            nn.LayerNorm(hidden_dim),
        )

    def forward(self, clinical_features: torch.Tensor) -> torch.Tensor:
        return self.net(clinical_features).unsqueeze(1)  # (B, 1, hidden_dim)


class GenomicEncoder(nn.Module):
    """Encode genomic variant and PRS features."""

    def __init__(self, n_genes: int = 6, prs_dim: int = 313, hidden_dim: int = 256):
        super().__init__()
        self.gene_embed = nn.Embedding(n_genes, 32)
        self.variant_proj = nn.Linear(4, 32)  # pathogenic/LP/VUS/negative one-hot
        self.prs_proj = nn.Sequential(
            nn.Linear(prs_dim, 128),
            nn.GELU(),
            nn.Linear(128, 64),
        )
        self.fusion = nn.Sequential(
            nn.Linear(32 + 32 + 64, hidden_dim),
            nn.GELU(),
            nn.LayerNorm(hidden_dim),
        )

    def forward(
        self,
        gene_ids: torch.Tensor,
        variant_status: torch.Tensor,
        prs_features: torch.Tensor,
    ) -> torch.Tensor:
        gene_emb = self.gene_embed(gene_ids).mean(dim=1)
        var_emb = self.variant_proj(variant_status)
        prs_emb = self.prs_proj(prs_features)
        combined = torch.cat([gene_emb, var_emb, prs_emb], dim=-1)
        return self.fusion(combined).unsqueeze(1)


class TemporalEncoder(nn.Module):
    """Encode longitudinal screening history with time-aware attention."""

    def __init__(
        self, event_dim: int = 16, hidden_dim: int = 256, max_events: int = 50
    ):
        super().__init__()
        self.event_proj = nn.Linear(event_dim, hidden_dim)
        self.time_proj = nn.Linear(1, hidden_dim)
        self.transformer = nn.TransformerEncoder(
            nn.TransformerEncoderLayer(
                d_model=hidden_dim,
                nhead=4,
                dim_feedforward=512,
                dropout=0.1,
                batch_first=True,
            ),
            num_layers=2,
        )
        self.pool = nn.AdaptiveAvgPool1d(1)

    def forward(
        self, events: torch.Tensor, timestamps: torch.Tensor
    ) -> torch.Tensor:
        event_emb = self.event_proj(events)
        time_emb = self.time_proj(timestamps.unsqueeze(-1))
        x = event_emb + time_emb
        x = self.transformer(x)
        return x.mean(dim=1, keepdim=True)


class MultimodalFusionNetwork(nn.Module):
    """End-to-end multimodal fusion for personalized risk prediction.

    Fuses imaging, clinical, genomic, and temporal modalities through
    cross-modal attention followed by gated fusion.
    """

    def __init__(
        self,
        hidden_dim: int = 256,
        n_risk_outputs: int = 3,  # 1-year, 5-year, lifetime
        n_heads: int = 8,
        dropout: float = 0.1,
    ):
        super().__init__()
        self.hidden_dim = hidden_dim

        # Modality encoders
        self.imaging_encoder = ImagingEncoder(hidden_dim=hidden_dim)
        self.clinical_encoder = ClinicalEncoder(hidden_dim=hidden_dim)
        self.genomic_encoder = GenomicEncoder(hidden_dim=hidden_dim)
        self.temporal_encoder = TemporalEncoder(hidden_dim=hidden_dim)

        # Cross-modal attention pairs
        self.img_clin_attn = CrossModalAttention(hidden_dim, n_heads, dropout)
        self.img_gen_attn = CrossModalAttention(hidden_dim, n_heads, dropout)
        self.clin_temp_attn = CrossModalAttention(hidden_dim, n_heads, dropout)
        self.gen_temp_attn = CrossModalAttention(hidden_dim, n_heads, dropout)

        # Gated fusion
        self.fusion = GatedFusion(4, hidden_dim)

        # Prediction heads
        self.risk_head = nn.Sequential(
            nn.Linear(hidden_dim, 128),
            nn.GELU(),
            nn.Dropout(dropout),
            nn.Linear(128, n_risk_outputs),
            nn.Sigmoid(),
        )
        self.uncertainty_head = nn.Sequential(
            nn.Linear(hidden_dim, 64),
            nn.GELU(),
            nn.Linear(64, n_risk_outputs),
            nn.Softplus(),
        )
        self.modality_importance = nn.Linear(hidden_dim, 4)

    def forward(
        self,
        imaging_features: torch.Tensor | None = None,
        clinical_features: torch.Tensor | None = None,
        gene_ids: torch.Tensor | None = None,
        variant_status: torch.Tensor | None = None,
        prs_features: torch.Tensor | None = None,
        events: torch.Tensor | None = None,
        timestamps: torch.Tensor | None = None,
    ) -> dict[str, torch.Tensor]:
        B = next(
            t.size(0)
            for t in [imaging_features, clinical_features, gene_ids, events]
            if t is not None
        )
        device = next(
            t.device
            for t in [imaging_features, clinical_features, gene_ids, events]
            if t is not None
        )

        # Encode each modality (use zeros if missing)
        if imaging_features is not None:
            img_emb = self.imaging_encoder(imaging_features)
        else:
            img_emb = torch.zeros(B, 1, self.hidden_dim, device=device)

        if clinical_features is not None:
            clin_emb = self.clinical_encoder(clinical_features)
        else:
            clin_emb = torch.zeros(B, 1, self.hidden_dim, device=device)

        if gene_ids is not None and variant_status is not None and prs_features is not None:
            gen_emb = self.genomic_encoder(gene_ids, variant_status, prs_features)
        else:
            gen_emb = torch.zeros(B, 1, self.hidden_dim, device=device)

        if events is not None and timestamps is not None:
            temp_emb = self.temporal_encoder(events, timestamps)
        else:
            temp_emb = torch.zeros(B, 1, self.hidden_dim, device=device)

        # Cross-modal attention
        img_enriched = self.img_clin_attn(img_emb, clin_emb)
        img_enriched = self.img_gen_attn(img_enriched, gen_emb)
        clin_enriched = self.clin_temp_attn(clin_emb, temp_emb)
        gen_enriched = self.gen_temp_attn(gen_emb, temp_emb)

        # Squeeze sequence dim
        modalities = [
            img_enriched.squeeze(1),
            clin_enriched.squeeze(1),
            gen_enriched.squeeze(1),
            temp_emb.squeeze(1),
        ]

        # Gated fusion
        fused = self.fusion(modalities)

        # Predictions
        risk_predictions = self.risk_head(fused)
        uncertainty = self.uncertainty_head(fused)
        importance = F.softmax(self.modality_importance(fused), dim=-1)

        return {
            "risk": risk_predictions,
            "uncertainty": uncertainty,
            "modality_importance": importance,
            "fused_embedding": fused,
        }
