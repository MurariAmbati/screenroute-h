# made by murari ambati
"""Multi-view mammogram fusion module.

Combines information from multiple mammographic views (CC, MLO) and
bilateral (left, right) imaging into a unified representation.
"""

from __future__ import annotations

import torch
import torch.nn as nn


class MultiViewFusion(nn.Module):
    """Cross-view attention fusion for multi-view mammography.

    Standard mammographic exam includes 4 views:
    - Left CC (craniocaudal)
    - Left MLO (mediolateral oblique)
    - Right CC
    - Right MLO

    This module uses cross-attention to fuse information across views,
    enabling the model to detect bilateral asymmetries and correlate
    findings across projections.
    """

    def __init__(
        self,
        feature_dim: int = 512,
        num_views: int = 4,
        nhead: int = 8,
        num_layers: int = 2,
        dropout: float = 0.1,
    ):
        super().__init__()
        self.num_views = num_views
        self.feature_dim = feature_dim

        # View-specific learned embeddings
        self.view_embeddings = nn.Embedding(num_views, feature_dim)

        # Cross-view transformer
        encoder_layer = nn.TransformerEncoderLayer(
            d_model=feature_dim,
            nhead=nhead,
            dim_feedforward=feature_dim * 2,
            dropout=dropout,
            activation="gelu",
            batch_first=True,
        )
        self.cross_view_transformer = nn.TransformerEncoder(
            encoder_layer, num_layers=num_layers
        )

        # Bilateral asymmetry detector
        self.asymmetry_detector = nn.Sequential(
            nn.Linear(feature_dim * 2, feature_dim),
            nn.GELU(),
            nn.Linear(feature_dim, 1),
            nn.Sigmoid(),
        )

        # Final fusion
        self.fusion_head = nn.Sequential(
            nn.Linear(feature_dim * num_views + 2, feature_dim),
            nn.LayerNorm(feature_dim),
            nn.GELU(),
        )

    def forward(
        self,
        view_features: torch.Tensor,
        view_mask: torch.Tensor | None = None,
    ) -> dict[str, torch.Tensor]:
        """Fuse multi-view mammographic features.

        Args:
            view_features: (batch, num_views, feature_dim)
            view_mask: (batch, num_views) boolean, True for missing views

        Returns:
            Dict with fused features and bilateral asymmetry scores.
        """
        batch_size = view_features.size(0)

        # Add view-specific position embeddings
        view_ids = torch.arange(self.num_views, device=view_features.device)
        view_embeds = self.view_embeddings(view_ids).unsqueeze(0).expand(batch_size, -1, -1)
        x = view_features + view_embeds

        # Cross-view attention
        x = self.cross_view_transformer(x, src_key_padding_mask=view_mask)

        # Bilateral asymmetry (compare left vs right CC, left vs right MLO)
        left_cc, left_mlo, right_cc, right_mlo = x[:, 0], x[:, 1], x[:, 2], x[:, 3]

        cc_asymmetry = self.asymmetry_detector(torch.cat([left_cc, right_cc], dim=-1))
        mlo_asymmetry = self.asymmetry_detector(torch.cat([left_mlo, right_mlo], dim=-1))

        # Concatenate all view features + asymmetry scores
        all_views = x.reshape(batch_size, -1)  # (batch, num_views * feature_dim)
        fused_input = torch.cat([all_views, cc_asymmetry, mlo_asymmetry], dim=-1)
        fused = self.fusion_head(fused_input)

        return {
            "fused_features": fused,
            "per_view_features": x,
            "cc_asymmetry": cc_asymmetry,
            "mlo_asymmetry": mlo_asymmetry,
        }
