# made by murari ambati
"""AI overlay generator for DICOM viewer integration.

Generates GradCAM and attention-based heatmaps that can be overlaid on
mammographic images in the Cornerstone.js viewer.
"""

from __future__ import annotations

from typing import Any

import torch
import torch.nn as nn
import torch.nn.functional as F


class GradCAM:
    """Gradient-weighted Class Activation Mapping for mammogram interpretation.

    Generates visual explanations highlighting which image regions contributed
    most to the model's prediction, critical for clinical trust and adoption.
    """

    def __init__(self, model: nn.Module, target_layer: str):
        self.model = model
        self.target_layer = target_layer
        self.gradients: torch.Tensor | None = None
        self.activations: torch.Tensor | None = None

        self._register_hooks()

    def _register_hooks(self) -> None:
        """Register forward and backward hooks on the target layer."""
        target = dict(self.model.named_modules())[self.target_layer]

        def forward_hook(_module: nn.Module, _input: Any, output: torch.Tensor) -> None:
            self.activations = output.detach()

        def backward_hook(_module: nn.Module, _grad_input: Any, grad_output: tuple[torch.Tensor, ...]) -> None:
            self.gradients = grad_output[0].detach()

        target.register_forward_hook(forward_hook)
        target.register_full_backward_hook(backward_hook)

    def generate(
        self,
        image: torch.Tensor,
        target_class: int | None = None,
    ) -> torch.Tensor:
        """Generate GradCAM heatmap.

        Args:
            image: (1, C, H, W) input image tensor.
            target_class: Class index for gradient computation. If None,
                          uses the predicted class.

        Returns:
            (1, H, W) heatmap tensor normalized to [0, 1].
        """
        self.model.eval()
        output = self.model(image)

        if isinstance(output, dict):
            logits = output.get("birads_logits", output.get("cls_logits"))
        else:
            logits = output

        if target_class is None:
            target_class = logits.argmax(dim=-1).item()

        self.model.zero_grad()
        target_score = logits[0, target_class]
        target_score.backward()

        # Compute GradCAM weights
        weights = self.gradients.mean(dim=[2, 3], keepdim=True)  # GAP over spatial dims
        cam = (weights * self.activations).sum(dim=1, keepdim=True)
        cam = F.relu(cam)

        # Normalize and resize to input resolution
        cam = cam - cam.min()
        cam = cam / (cam.max() + 1e-8)
        cam = F.interpolate(cam, size=image.shape[2:], mode="bilinear", align_corners=False)

        return cam.squeeze(1)

    def generate_multi_class(
        self, image: torch.Tensor, classes: list[int]
    ) -> dict[int, torch.Tensor]:
        """Generate GradCAM heatmaps for multiple target classes."""
        return {cls: self.generate(image, target_class=cls) for cls in classes}


class AttentionOverlayGenerator:
    """Generates attention-based overlays for the DICOM viewer.

    Converts attention maps from the multi-view fusion module into
    DICOM-compatible overlay format for visualization in Cornerstone.js.
    """

    @staticmethod
    def attention_to_overlay(
        attention_map: torch.Tensor,
        original_size: tuple[int, int],
        colormap: str = "jet",
        alpha: float = 0.4,
    ) -> dict[str, Any]:
        """Convert attention map to overlay specification.

        Returns:
            Dict with overlay data ready for Cornerstone.js rendering:
            - data: numpy array of the heatmap
            - dimensions: (width, height)
            - alpha: overlay transparency
            - colormap: colormap name
        """
        # Resize attention to original image dimensions
        resized = F.interpolate(
            attention_map.unsqueeze(0).unsqueeze(0),
            size=original_size,
            mode="bilinear",
            align_corners=False,
        ).squeeze().cpu()

        return {
            "data": resized.numpy(),
            "dimensions": {"width": original_size[1], "height": original_size[0]},
            "alpha": alpha,
            "colormap": colormap,
            "min_value": float(resized.min()),
            "max_value": float(resized.max()),
        }
