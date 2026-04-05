# made by murari ambati
"""Advanced data augmentation for breast cancer screening datasets."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any

import numpy as np


class AugmentationType(str, Enum):
    SMOTE = "smote"
    ADASYN = "adasyn"
    RANDOM_OVERSAMPLING = "random_oversampling"
    MIXUP = "mixup"
    CUTMIX = "cutmix"
    GAUSSIAN_NOISE = "gaussian_noise"
    FEATURE_PERTURBATION = "feature_perturbation"
    TIME_WARPING = "time_warping"
    SYNTHETIC_MINORITY = "synthetic_minority"
    CONDITIONAL_GAN = "conditional_gan"


@dataclass
class AugmentationConfig:
    aug_type: AugmentationType
    target_ratio: float = 1.0
    k_neighbors: int = 5
    noise_std: float = 0.01
    alpha: float = 0.2
    preserve_correlations: bool = True
    seed: int = 42


class SMOTEAugmenter:
    """Synthetic Minority Over-sampling Technique for imbalanced screening data."""

    def __init__(self, config: AugmentationConfig):
        self.config = config
        self.rng = np.random.default_rng(config.seed)

    def fit_resample(
        self, features: np.ndarray, labels: np.ndarray
    ) -> tuple[np.ndarray, np.ndarray]:
        minority_mask = labels == 1
        minority_samples = features[minority_mask]
        majority_samples = features[~minority_mask]

        n_minority = minority_samples.shape[0]
        n_majority = majority_samples.shape[0]
        n_synthetic = int(n_majority * self.config.target_ratio) - n_minority

        if n_synthetic <= 0:
            return features, labels

        synthetic = np.zeros((n_synthetic, features.shape[1]))

        for i in range(n_synthetic):
            idx = self.rng.integers(0, n_minority)
            sample = minority_samples[idx]

            distances = np.linalg.norm(minority_samples - sample, axis=1)
            neighbor_indices = np.argsort(distances)[1 : self.config.k_neighbors + 1]
            neighbor_idx = self.rng.choice(neighbor_indices)
            neighbor = minority_samples[neighbor_idx]

            lam = self.rng.random()
            synthetic[i] = sample + lam * (neighbor - sample)

        augmented_features = np.vstack([features, synthetic])
        augmented_labels = np.concatenate(
            [labels, np.ones(n_synthetic, dtype=labels.dtype)]
        )

        return augmented_features, augmented_labels


class MixupAugmenter:
    """Mixup augmentation for risk prediction features."""

    def __init__(self, alpha: float = 0.2, seed: int = 42):
        self.alpha = alpha
        self.rng = np.random.default_rng(seed)

    def augment(
        self,
        features: np.ndarray,
        labels: np.ndarray,
        n_augmented: int,
    ) -> tuple[np.ndarray, np.ndarray]:
        n_samples = features.shape[0]
        synthetic_features = []
        synthetic_labels = []

        for _ in range(n_augmented):
            i, j = self.rng.integers(0, n_samples, size=2)
            lam = self.rng.beta(self.alpha, self.alpha)
            mixed_feature = lam * features[i] + (1 - lam) * features[j]
            mixed_label = lam * labels[i] + (1 - lam) * labels[j]
            synthetic_features.append(mixed_feature)
            synthetic_labels.append(mixed_label)

        return (
            np.vstack([features, np.array(synthetic_features)]),
            np.concatenate([labels, np.array(synthetic_labels)]),
        )


class TemporalAugmenter:
    """Time-series augmentation for longitudinal screening histories."""

    def __init__(self, seed: int = 42):
        self.rng = np.random.default_rng(seed)

    def time_warp(self, sequence: np.ndarray, sigma: float = 0.2) -> np.ndarray:
        seq_len = len(sequence)
        warp_steps = np.arange(seq_len, dtype=float)
        random_warps = self.rng.normal(0, sigma, seq_len).cumsum()
        random_warps -= random_warps.mean()
        warped_steps = warp_steps + random_warps
        warped_steps = np.clip(warped_steps, 0, seq_len - 1)
        warped_steps = np.sort(warped_steps)
        return np.interp(np.arange(seq_len), warped_steps, sequence)

    def magnitude_warp(
        self, sequence: np.ndarray, sigma: float = 0.1
    ) -> np.ndarray:
        scales = self.rng.normal(1.0, sigma, len(sequence))
        return sequence * scales

    def window_slice(
        self, sequence: np.ndarray, reduce_ratio: float = 0.9
    ) -> np.ndarray:
        target_len = max(1, int(len(sequence) * reduce_ratio))
        start = self.rng.integers(0, len(sequence) - target_len + 1)
        sliced = sequence[start : start + target_len]
        return np.interp(
            np.linspace(0, target_len - 1, len(sequence)),
            np.arange(target_len),
            sliced,
        )


@dataclass
class DataVersion:
    version_id: str
    parent_version: str | None = None
    created_at: str = ""
    description: str = ""
    row_count: int = 0
    column_count: int = 0
    schema_hash: str = ""
    data_hash: str = ""
    transformations: list[dict[str, Any]] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        if not self.created_at:
            self.created_at = datetime.utcnow().isoformat()


class DataVersionManager:
    """Git-like data versioning for screening datasets."""

    def __init__(self):
        self.versions: dict[str, DataVersion] = {}
        self.current_version: str | None = None

    def commit(
        self,
        data: np.ndarray,
        description: str,
        transformations: list[dict[str, Any]] | None = None,
    ) -> DataVersion:
        data_bytes = data.tobytes()
        data_hash = hashlib.sha256(data_bytes).hexdigest()[:16]
        schema_hash = hashlib.sha256(
            json.dumps({"shape": list(data.shape), "dtype": str(data.dtype)}).encode()
        ).hexdigest()[:16]

        version_id = f"v_{data_hash[:8]}_{datetime.utcnow().strftime('%Y%m%d%H%M%S')}"

        version = DataVersion(
            version_id=version_id,
            parent_version=self.current_version,
            description=description,
            row_count=data.shape[0],
            column_count=data.shape[1] if data.ndim > 1 else 1,
            schema_hash=schema_hash,
            data_hash=data_hash,
            transformations=transformations or [],
        )

        self.versions[version_id] = version
        self.current_version = version_id
        return version

    def get_lineage(self, version_id: str) -> list[DataVersion]:
        lineage = []
        current = version_id
        while current:
            if current not in self.versions:
                break
            v = self.versions[current]
            lineage.append(v)
            current = v.parent_version
        return list(reversed(lineage))

    def diff(self, v1_id: str, v2_id: str) -> dict[str, Any]:
        v1 = self.versions.get(v1_id)
        v2 = self.versions.get(v2_id)
        if not v1 or not v2:
            return {"error": "Version not found"}

        return {
            "row_diff": v2.row_count - v1.row_count,
            "col_diff": v2.column_count - v1.column_count,
            "schema_changed": v1.schema_hash != v2.schema_hash,
            "data_changed": v1.data_hash != v2.data_hash,
            "transformations_since": v2.transformations,
        }
