# made by murari ambati
"""Mammogram-specific data augmentations.

Implements clinically-aware augmentations that preserve diagnostic information
while adding training variance.
"""

from __future__ import annotations

import random
from dataclasses import dataclass

import torch
import torch.nn.functional as F
import torchvision.transforms.v2 as T
from torchvision.transforms.v2 import functional as TF


@dataclass
class AugmentationConfig:
    """Configuration for mammogram augmentations."""
    horizontal_flip_prob: float = 0.5
    rotation_degrees: float = 10.0
    brightness_range: tuple[float, float] = (0.85, 1.15)
    contrast_range: tuple[float, float] = (0.85, 1.15)
    gaussian_noise_std: float = 0.02
    elastic_alpha: float = 50.0
    elastic_sigma: float = 5.0
    crop_scale: tuple[float, float] = (0.85, 1.0)
    mixup_alpha: float = 0.2


class MammogramAugmentation:
    """Clinically-aware augmentation pipeline for mammographic images.

    Key considerations:
    - No vertical flips (would invert anatomy)
    - Limited rotation (mammograms have consistent orientation)
    - Preserves microcalcification patterns (no aggressive blurring)
    - Optional CutMix/MixUp for regularization
    """

    def __init__(self, config: AugmentationConfig | None = None, training: bool = True):
        self.config = config or AugmentationConfig()
        self.training = training

        self.train_transform = T.Compose([
            T.RandomHorizontalFlip(p=self.config.horizontal_flip_prob),
            T.RandomRotation(degrees=self.config.rotation_degrees),
            T.RandomResizedCrop(
                size=(1024, 768),
                scale=self.config.crop_scale,
                ratio=(0.7, 0.85),
                antialias=True,
            ),
            T.ColorJitter(
                brightness=(self.config.brightness_range[0] - 1, self.config.brightness_range[1] - 1),
                contrast=(self.config.contrast_range[0] - 1, self.config.contrast_range[1] - 1),
            ),
        ])

        self.eval_transform = T.Compose([
            T.Resize(size=(1024, 768), antialias=True),
        ])

    def __call__(self, image: torch.Tensor) -> torch.Tensor:
        if self.training:
            image = self.train_transform(image)
            image = self._add_gaussian_noise(image)
        else:
            image = self.eval_transform(image)
        return image

    def _add_gaussian_noise(self, image: torch.Tensor) -> torch.Tensor:
        """Add Gaussian noise for regularization."""
        if self.config.gaussian_noise_std > 0:
            noise = torch.randn_like(image) * self.config.gaussian_noise_std
            image = (image + noise).clamp(0, 1)
        return image

    @staticmethod
    def mixup(
        images: torch.Tensor,
        labels: torch.Tensor,
        alpha: float = 0.2,
    ) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor, float]:
        """MixUp augmentation for mammogram batches.

        Returns:
            Tuple of (mixed_images, labels_a, labels_b, lam)
        """
        lam = random.betavariate(alpha, alpha) if alpha > 0 else 1.0
        batch_size = images.size(0)
        index = torch.randperm(batch_size, device=images.device)

        mixed_images = lam * images + (1 - lam) * images[index]
        return mixed_images, labels, labels[index], lam
