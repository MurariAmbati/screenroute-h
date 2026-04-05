# made by murari ambati
"""Lesion detection module using feature pyramid network on mammogram features.

Detects and localizes suspicious lesions in mammographic images, outputting
bounding boxes, confidence scores, and lesion type classifications.
"""

from __future__ import annotations

import torch
import torch.nn as nn
import torch.nn.functional as F


class LesionDetectionHead(nn.Module):
    """Lesion detection head operating on spatial feature maps.

    Uses a lightweight Feature Pyramid Network (FPN) approach with anchor-free
    detection (FCOS-style) for mammographic lesion localization.
    """

    LESION_TYPES = [
        "mass",
        "calcification_cluster",
        "architectural_distortion",
        "asymmetry",
        "skin_thickening",
    ]

    def __init__(
        self,
        in_channels: int = 512,
        hidden_channels: int = 256,
        num_classes: int = 5,
        num_anchors: int = 1,  # Anchor-free: 1 prediction per location
    ):
        super().__init__()
        self.num_classes = num_classes

        # Shared convolution tower
        self.shared_tower = nn.Sequential(
            nn.Conv2d(in_channels, hidden_channels, 3, padding=1),
            nn.GroupNorm(32, hidden_channels),
            nn.GELU(),
            nn.Conv2d(hidden_channels, hidden_channels, 3, padding=1),
            nn.GroupNorm(32, hidden_channels),
            nn.GELU(),
        )

        # Classification head
        self.cls_head = nn.Sequential(
            nn.Conv2d(hidden_channels, hidden_channels, 3, padding=1),
            nn.GELU(),
            nn.Conv2d(hidden_channels, num_classes, 1),
        )

        # Bounding box regression head (FCOS-style: l, t, r, b distances)
        self.box_head = nn.Sequential(
            nn.Conv2d(hidden_channels, hidden_channels, 3, padding=1),
            nn.GELU(),
            nn.Conv2d(hidden_channels, 4, 1),
        )

        # Centerness head (for FCOS quality estimation)
        self.centerness_head = nn.Sequential(
            nn.Conv2d(hidden_channels, hidden_channels, 3, padding=1),
            nn.GELU(),
            nn.Conv2d(hidden_channels, 1, 1),
        )

    def forward(self, feature_map: torch.Tensor) -> dict[str, torch.Tensor]:
        """Detect lesions from spatial feature maps.

        Args:
            feature_map: (batch, C, H, W) spatial features from backbone.

        Returns:
            Dict with:
            - cls_logits: (batch, num_classes, H, W) classification logits
            - box_pred: (batch, 4, H, W) bbox regression (l, t, r, b)
            - centerness: (batch, 1, H, W) centerness scores
        """
        shared = self.shared_tower(feature_map)

        return {
            "cls_logits": self.cls_head(shared),
            "box_pred": F.relu(self.box_head(shared)),  # distances must be positive
            "centerness": self.centerness_head(shared),
        }

    def decode_predictions(
        self,
        cls_logits: torch.Tensor,
        box_pred: torch.Tensor,
        centerness: torch.Tensor,
        score_threshold: float = 0.5,
    ) -> list[dict[str, torch.Tensor]]:
        """Decode raw predictions into bounding boxes and scores.

        Returns a list (per batch item) of dicts with:
        - boxes: (N, 4) detected bounding boxes
        - scores: (N,) confidence scores
        - labels: (N,) lesion type labels
        """
        batch_size = cls_logits.size(0)
        results = []

        for b in range(batch_size):
            cls_probs = cls_logits[b].sigmoid()  # (C, H, W)
            center_scores = centerness[b, 0].sigmoid()  # (H, W)

            # Combine classification and centerness for final score
            max_cls_probs, max_cls_labels = cls_probs.max(dim=0)  # (H, W)
            final_scores = (max_cls_probs * center_scores).flatten()
            labels = max_cls_labels.flatten()

            # Filter by threshold
            keep = final_scores > score_threshold
            results.append({
                "boxes": box_pred[b].permute(1, 2, 0).reshape(-1, 4)[keep],
                "scores": final_scores[keep],
                "labels": labels[keep],
            })

        return results
