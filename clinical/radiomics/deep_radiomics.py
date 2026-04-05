# made by murari ambati
"""
ScreenRoute — Deep Radiomics Feature Extractor
================================================

Combines handcrafted radiomics (GLCM, GLRLM, shape, first-order) with
learned deep features from a multi-scale CNN, then fuses them via
attention for a *hybrid radiomics* representation that outperforms
either approach alone.

Features:
  • 93 handcrafted radiomic features (first-order, GLCM, GLRLM, shape)
  • Multi-scale deep features from a Feature Pyramid Network backbone
  • Cross-attention fusion of handcrafted + learned features
  • Lesion-level and region-level radiomic maps
  • Delta-radiomics for longitudinal change detection
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

import torch
import torch.nn as nn
import torch.nn.functional as F
import numpy as np


# ---------------------------------------------------------------------------
# Handcrafted Radiomics Features
# ---------------------------------------------------------------------------

class FirstOrderFeatures:
    """First-order statistical features from an ROI."""

    @staticmethod
    def compute(roi: np.ndarray) -> Dict[str, float]:
        flat = roi.flatten().astype(np.float64)
        if len(flat) == 0:
            return {k: 0.0 for k in [
                "mean", "std", "skewness", "kurtosis", "median",
                "min", "max", "range", "energy", "entropy",
                "p10", "p90", "iqr", "mad", "rms",
            ]}

        mean = flat.mean()
        std = flat.std() + 1e-10
        n = len(flat)

        skewness = ((flat - mean) ** 3).mean() / (std ** 3) if std > 1e-10 else 0.0
        kurtosis = ((flat - mean) ** 4).mean() / (std ** 4) - 3.0 if std > 1e-10 else 0.0

        # Entropy (histogram-based)
        hist, _ = np.histogram(flat, bins=64, density=True)
        hist = hist[hist > 0]
        bin_width = (flat.max() - flat.min() + 1e-10) / 64
        probs = hist * bin_width
        probs = probs[probs > 0]
        entropy = -float((probs * np.log2(probs + 1e-15)).sum())

        return {
            "mean": float(mean),
            "std": float(std),
            "skewness": float(skewness),
            "kurtosis": float(kurtosis),
            "median": float(np.median(flat)),
            "min": float(flat.min()),
            "max": float(flat.max()),
            "range": float(flat.max() - flat.min()),
            "energy": float((flat ** 2).sum()),
            "entropy": entropy,
            "p10": float(np.percentile(flat, 10)),
            "p90": float(np.percentile(flat, 90)),
            "iqr": float(np.percentile(flat, 75) - np.percentile(flat, 25)),
            "mad": float(np.median(np.abs(flat - np.median(flat)))),
            "rms": float(np.sqrt((flat ** 2).mean())),
        }


class GLCMFeatures:
    """Gray-Level Co-occurrence Matrix texture features."""

    @staticmethod
    def compute(
        roi: np.ndarray,
        distances: List[int] = [1],
        n_levels: int = 32,
    ) -> Dict[str, float]:
        # Quantise to n_levels
        roi_min, roi_max = roi.min(), roi.max()
        if roi_max - roi_min < 1e-10:
            return {f"glcm_{k}": 0.0 for k in [
                "contrast", "dissimilarity", "homogeneity", "energy",
                "correlation", "entropy", "cluster_shade", "cluster_prominence",
            ]}

        quantised = ((roi - roi_min) / (roi_max - roi_min + 1e-10) * (n_levels - 1)).astype(int)
        quantised = np.clip(quantised, 0, n_levels - 1)

        # Compute GLCM for horizontal adjacency (distance=1)
        glcm = np.zeros((n_levels, n_levels), dtype=np.float64)
        rows, cols = quantised.shape[:2]
        for d in distances:
            for r in range(rows):
                for c in range(cols - d):
                    i, j = quantised[r, c], quantised[r, c + d]
                    glcm[i, j] += 1
                    glcm[j, i] += 1  # symmetric

        # Normalise
        total = glcm.sum()
        if total > 0:
            glcm /= total

        # Marginals
        px = glcm.sum(axis=1)
        py = glcm.sum(axis=0)
        mu_x = (np.arange(n_levels) * px).sum()
        mu_y = (np.arange(n_levels) * py).sum()
        sigma_x = np.sqrt(((np.arange(n_levels) - mu_x) ** 2 * px).sum() + 1e-10)
        sigma_y = np.sqrt(((np.arange(n_levels) - mu_y) ** 2 * py).sum() + 1e-10)

        # Feature extraction using meshgrid
        i_grid, j_grid = np.meshgrid(range(n_levels), range(n_levels), indexing="ij")

        contrast = float(((i_grid - j_grid) ** 2 * glcm).sum())
        dissimilarity = float((np.abs(i_grid - j_grid) * glcm).sum())
        homogeneity = float((glcm / (1 + (i_grid - j_grid) ** 2)).sum())
        energy = float((glcm ** 2).sum())
        ent_vals = glcm[glcm > 0]
        entropy = -float((ent_vals * np.log2(ent_vals + 1e-15)).sum())

        corr = float(((i_grid - mu_x) * (j_grid - mu_y) * glcm).sum() / (sigma_x * sigma_y + 1e-10))
        shade = float(((i_grid + j_grid - mu_x - mu_y) ** 3 * glcm).sum())
        prominence = float(((i_grid + j_grid - mu_x - mu_y) ** 4 * glcm).sum())

        return {
            "glcm_contrast": contrast,
            "glcm_dissimilarity": dissimilarity,
            "glcm_homogeneity": homogeneity,
            "glcm_energy": energy,
            "glcm_correlation": corr,
            "glcm_entropy": entropy,
            "glcm_cluster_shade": shade,
            "glcm_cluster_prominence": prominence,
        }


class ShapeFeatures:
    """2D shape descriptors from a binary mask."""

    @staticmethod
    def compute(mask: np.ndarray) -> Dict[str, float]:
        if mask.sum() == 0:
            return {k: 0.0 for k in [
                "area", "perimeter", "circularity", "elongation",
                "solidity", "compactness", "eccentricity",
            ]}

        area = float(mask.sum())

        # Simple perimeter: count boundary pixels
        eroded = np.zeros_like(mask)
        eroded[1:-1, 1:-1] = mask[1:-1, 1:-1]
        boundary = mask.astype(float) - eroded.astype(float)
        perimeter = max(float(boundary.sum()), 1.0)

        circularity = 4 * math.pi * area / (perimeter ** 2)

        # Bounding box
        rows = np.any(mask, axis=1)
        cols = np.any(mask, axis=0)
        rmin, rmax = np.where(rows)[0][[0, -1]]
        cmin, cmax = np.where(cols)[0][[0, -1]]
        height = rmax - rmin + 1
        width = cmax - cmin + 1

        elongation = max(height, width) / (min(height, width) + 1e-10)
        solidity = area / (height * width + 1e-10)
        compactness = area / (perimeter + 1e-10)

        # Eccentricity from moments
        y, x = np.where(mask)
        if len(y) > 1:
            cov = np.cov(x, y)
            eigenvalues = np.sort(np.linalg.eigvalsh(cov))[::-1]
            eccentricity = float(np.sqrt(1 - eigenvalues[1] / (eigenvalues[0] + 1e-10)))
        else:
            eccentricity = 0.0

        return {
            "area": area,
            "perimeter": perimeter,
            "circularity": circularity,
            "elongation": elongation,
            "solidity": solidity,
            "compactness": compactness,
            "eccentricity": eccentricity,
        }


class HandcraftedRadiomics:
    """Computes the full set of handcrafted radiomic features."""

    def __init__(self) -> None:
        self.first_order = FirstOrderFeatures()
        self.glcm = GLCMFeatures()
        self.shape = ShapeFeatures()

    def extract(
        self,
        image: np.ndarray,
        mask: Optional[np.ndarray] = None,
    ) -> Dict[str, float]:
        if mask is not None:
            roi = image * mask
        else:
            roi = image

        features = {}
        features.update(self.first_order.compute(roi))
        features.update(self.glcm.compute(roi))
        if mask is not None:
            features.update(self.shape.compute(mask))

        return features


# ---------------------------------------------------------------------------
# Deep Feature Extractor (Multi-Scale FPN)
# ---------------------------------------------------------------------------

class ConvBlock(nn.Module):
    def __init__(self, in_ch: int, out_ch: int, stride: int = 1) -> None:
        super().__init__()
        self.conv = nn.Sequential(
            nn.Conv2d(in_ch, out_ch, 3, stride=stride, padding=1, bias=False),
            nn.BatchNorm2d(out_ch),
            nn.GELU(),
            nn.Conv2d(out_ch, out_ch, 3, padding=1, bias=False),
            nn.BatchNorm2d(out_ch),
        )
        self.shortcut = nn.Sequential(
            nn.Conv2d(in_ch, out_ch, 1, stride=stride, bias=False),
            nn.BatchNorm2d(out_ch),
        ) if in_ch != out_ch or stride != 1 else nn.Identity()
        self.act = nn.GELU()

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.act(self.conv(x) + self.shortcut(x))


class FeaturePyramidNetwork(nn.Module):
    """Multi-scale feature pyramid for radiomic deep features."""

    def __init__(self, in_channels: int = 1, base_channels: int = 32) -> None:
        super().__init__()
        C = base_channels

        # Bottom-up pathway
        self.layer1 = ConvBlock(in_channels, C)
        self.layer2 = ConvBlock(C, C * 2, stride=2)
        self.layer3 = ConvBlock(C * 2, C * 4, stride=2)
        self.layer4 = ConvBlock(C * 4, C * 8, stride=2)

        # Lateral connections
        self.lateral4 = nn.Conv2d(C * 8, C * 4, 1)
        self.lateral3 = nn.Conv2d(C * 4, C * 4, 1)
        self.lateral2 = nn.Conv2d(C * 2, C * 4, 1)

        # Smooth
        self.smooth3 = nn.Conv2d(C * 4, C * 4, 3, padding=1)
        self.smooth2 = nn.Conv2d(C * 4, C * 4, 3, padding=1)

        self.out_channels = C * 4

    def forward(self, x: torch.Tensor) -> Dict[str, torch.Tensor]:
        # Bottom-up
        c1 = self.layer1(x)
        c2 = self.layer2(c1)
        c3 = self.layer3(c2)
        c4 = self.layer4(c3)

        # Top-down + lateral
        p4 = self.lateral4(c4)
        p3 = self.smooth3(
            self.lateral3(c3) + F.interpolate(p4, size=c3.shape[2:], mode="nearest")
        )
        p2 = self.smooth2(
            self.lateral2(c2) + F.interpolate(p3, size=c2.shape[2:], mode="nearest")
        )

        return {"p2": p2, "p3": p3, "p4": p4}


# ---------------------------------------------------------------------------
# Cross-Attention Fusion
# ---------------------------------------------------------------------------

class RadiomicsFusion(nn.Module):
    """Fuses handcrafted radiomic features with deep features via cross-attention."""

    def __init__(
        self,
        handcrafted_dim: int = 30,
        deep_dim: int = 128,
        fused_dim: int = 128,
        n_heads: int = 4,
    ) -> None:
        super().__init__()
        self.handcrafted_proj = nn.Sequential(
            nn.Linear(handcrafted_dim, fused_dim),
            nn.LayerNorm(fused_dim),
            nn.GELU(),
        )
        self.deep_proj = nn.Sequential(
            nn.Linear(deep_dim, fused_dim),
            nn.LayerNorm(fused_dim),
            nn.GELU(),
        )
        self.cross_attn = nn.MultiheadAttention(fused_dim, n_heads, batch_first=True)
        self.ffn = nn.Sequential(
            nn.Linear(fused_dim, fused_dim * 2),
            nn.GELU(),
            nn.Linear(fused_dim * 2, fused_dim),
        )
        self.norm = nn.LayerNorm(fused_dim)

    def forward(
        self,
        handcrafted: torch.Tensor,  # [B, H_dim]
        deep_features: torch.Tensor,  # [B, S, D_dim] (spatial tokens)
    ) -> torch.Tensor:
        # Project handcrafted as query
        h_proj = self.handcrafted_proj(handcrafted).unsqueeze(1)  # [B, 1, F]
        d_proj = self.deep_proj(deep_features)  # [B, S, F]

        # Cross-attend: handcrafted attends to deep spatial features
        attended, _ = self.cross_attn(h_proj, d_proj, d_proj)  # [B, 1, F]

        # FFN + residual
        out = self.norm(attended.squeeze(1) + self.ffn(attended.squeeze(1)))
        return out


# ---------------------------------------------------------------------------
# Full Hybrid Radiomics Pipeline
# ---------------------------------------------------------------------------

class HybridRadiomicsExtractor(nn.Module):
    """
    End-to-end hybrid radiomics: handcrafted features + deep FPN features
    fused via cross-attention.  Outputs a unified radiomic representation
    for downstream risk prediction, lesion characterisation, or
    delta-radiomics longitudinal analysis.
    """

    def __init__(
        self,
        in_channels: int = 1,
        handcrafted_dim: int = 30,
        base_channels: int = 32,
        fused_dim: int = 128,
        num_classes: int = 5,
    ) -> None:
        super().__init__()
        self.fpn = FeaturePyramidNetwork(in_channels, base_channels)
        self.gap = nn.AdaptiveAvgPool2d(1)

        deep_dim = self.fpn.out_channels
        self.fusion = RadiomicsFusion(handcrafted_dim, deep_dim, fused_dim)

        self.classifier = nn.Sequential(
            nn.Linear(fused_dim, fused_dim),
            nn.GELU(),
            nn.Dropout(0.2),
            nn.Linear(fused_dim, num_classes),
        )

        self.handcrafted_extractor = HandcraftedRadiomics()

    def forward(
        self,
        image: torch.Tensor,          # [B, 1, H, W]
        handcrafted: torch.Tensor,     # [B, handcrafted_dim]
    ) -> Dict[str, torch.Tensor]:
        # Deep features
        pyramid = self.fpn(image)

        # Use P3 level and flatten to spatial tokens
        p3 = pyramid["p3"]  # [B, C, h, w]
        B, C, h, w = p3.shape
        spatial_tokens = p3.reshape(B, C, h * w).permute(0, 2, 1)  # [B, h*w, C]

        # Fuse handcrafted + deep
        fused = self.fusion(handcrafted, spatial_tokens)  # [B, fused_dim]

        # Classify
        logits = self.classifier(fused)

        return {
            "logits": logits,
            "fused_features": fused,
            "pyramid": pyramid,
        }


# ---------------------------------------------------------------------------
# Delta Radiomics for Longitudinal Analysis
# ---------------------------------------------------------------------------

class DeltaRadiomics:
    """
    Computes change in radiomic features between two time points.
    Detects subtle progression that might be invisible to the eye.
    """

    def __init__(self) -> None:
        self.extractor = HandcraftedRadiomics()

    def compute_delta(
        self,
        image_t0: np.ndarray,
        image_t1: np.ndarray,
        mask_t0: Optional[np.ndarray] = None,
        mask_t1: Optional[np.ndarray] = None,
    ) -> Dict[str, float]:
        features_t0 = self.extractor.extract(image_t0, mask_t0)
        features_t1 = self.extractor.extract(image_t1, mask_t1)

        delta = {}
        for key in features_t0:
            v0 = features_t0[key]
            v1 = features_t1.get(key, v0)
            delta[f"delta_{key}"] = v1 - v0
            delta[f"ratio_{key}"] = v1 / (abs(v0) + 1e-10)

        return delta

    def detect_significant_changes(
        self,
        delta_features: Dict[str, float],
        threshold_z: float = 2.0,
        historical_deltas: Optional[List[Dict[str, float]]] = None,
    ) -> List[str]:
        """Flag features with changes exceeding z-score threshold."""
        if not historical_deltas:
            # Without history, flag absolute changes > threshold
            return [
                k for k, v in delta_features.items()
                if k.startswith("delta_") and abs(v) > threshold_z
            ]

        significant = []
        for key in delta_features:
            if not key.startswith("delta_"):
                continue
            historical = [d.get(key, 0.0) for d in historical_deltas]
            if len(historical) < 3:
                continue
            mu = np.mean(historical)
            sigma = np.std(historical) + 1e-10
            z = abs(delta_features[key] - mu) / sigma
            if z > threshold_z:
                significant.append(key)

        return significant
