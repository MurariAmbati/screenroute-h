# made by murari ambati
"""Mammogram backbone feature extractor using pretrained ConvNeXt/EfficientNet.

Extracts deep features from mammographic images for downstream tasks including
density classification, lesion detection, BI-RADS prediction, and risk assessment.
"""

from __future__ import annotations

import torch
import torch.nn as nn

try:
    import timm
except ImportError:
    timm = None


class MammogramBackbone(nn.Module):
    """Pretrained CNN backbone adapted for mammographic images.

    Supports multiple architectures via timm:
    - ConvNeXt-V2 (default, best accuracy/efficiency trade-off)
    - EfficientNet-V2
    - ResNet-50 (baseline)

    Adapts the input layer for single-channel (grayscale) or multi-view inputs.
    """

    SUPPORTED_ARCHITECTURES = [
        "convnextv2_base.fcmae_ft_in22k_in1k",
        "efficientnetv2_rw_m.agc_in1k",
        "resnet50.a1_in1k",
    ]

    def __init__(
        self,
        architecture: str = "convnextv2_base.fcmae_ft_in22k_in1k",
        pretrained: bool = True,
        in_channels: int = 1,
        frozen_stages: int = 2,
        output_dim: int = 512,
    ):
        super().__init__()
        if timm is None:
            raise ImportError("timm is required for MammogramBackbone. Install via: pip install timm")

        self.backbone = timm.create_model(
            architecture,
            pretrained=pretrained,
            in_chans=in_channels,
            num_classes=0,  # Remove classification head
            global_pool="avg",
        )

        # Freeze early stages for transfer learning
        self._freeze_stages(frozen_stages)

        # Get backbone output dimension
        with torch.no_grad():
            dummy = torch.randn(1, in_channels, 224, 224)
            backbone_dim = self.backbone(dummy).shape[-1]

        self.projection = nn.Sequential(
            nn.Linear(backbone_dim, output_dim),
            nn.LayerNorm(output_dim),
            nn.GELU(),
        )
        self.output_dim = output_dim

    def _freeze_stages(self, num_stages: int) -> None:
        """Freeze the first N stages of the backbone."""
        if num_stages <= 0:
            return
        children = list(self.backbone.children())
        for i, child in enumerate(children[:num_stages]):
            for param in child.parameters():
                param.requires_grad = False

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """Extract features from mammographic images.

        Args:
            x: (batch, channels, H, W) image tensor.

        Returns:
            (batch, output_dim) feature tensor.
        """
        features = self.backbone(x)
        return self.projection(features)

    def extract_spatial_features(self, x: torch.Tensor) -> torch.Tensor:
        """Extract spatial feature maps (before global pooling).

        Useful for lesion detection and attention visualization.
        """
        return self.backbone.forward_features(x)
