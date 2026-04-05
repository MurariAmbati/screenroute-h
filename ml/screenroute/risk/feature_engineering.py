# made by murari ambati
"""Feature engineering for risk models.

Handles transformation of raw patient data into model-ready tensors,
including normalization, categorical encoding, and missing value imputation.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import torch


@dataclass
class RiskFeatureConfig:
    """Configuration for risk feature engineering."""

    continuous_features: list[str] = field(default_factory=lambda: [
        "age", "bmi", "age_at_menarche", "age_at_first_birth",
        "hrt_duration_years", "youngest_relative_dx_age",
    ])
    categorical_features: list[str] = field(default_factory=lambda: [
        "race_ethnicity", "breast_density", "menopausal_status",
        "hrt_use", "prior_biopsy", "atypical_hyperplasia",
    ])
    # Population-level statistics for z-score normalization
    continuous_means: dict[str, float] = field(default_factory=lambda: {
        "age": 55.0, "bmi": 27.5, "age_at_menarche": 12.5,
        "age_at_first_birth": 25.0, "hrt_duration_years": 2.0,
        "youngest_relative_dx_age": 55.0,
    })
    continuous_stds: dict[str, float] = field(default_factory=lambda: {
        "age": 10.0, "bmi": 5.5, "age_at_menarche": 1.5,
        "age_at_first_birth": 5.0, "hrt_duration_years": 4.0,
        "youngest_relative_dx_age": 12.0,
    })


class RiskFeatureEngineer:
    """Transforms raw patient dictionaries into model-ready tensors."""

    def __init__(self, config: RiskFeatureConfig | None = None):
        self.config = config or RiskFeatureConfig()

    def _normalize_continuous(self, value: float, feature: str) -> float:
        mean = self.config.continuous_means.get(feature, 0.0)
        std = self.config.continuous_stds.get(feature, 1.0)
        return (value - mean) / std

    def encode_bcsc_features(self, patient: dict) -> torch.Tensor:
        """Encode features for the BCSC model."""
        from screenroute.risk.bcsc_model import BCSCRiskModel

        values = []
        for feat in BCSCRiskModel.INPUT_FEATURES:
            raw = patient.get(feat, 0.0)
            if feat in self.config.continuous_features:
                values.append(self._normalize_continuous(float(raw), feat))
            else:
                values.append(float(raw))
        return torch.tensor(values, dtype=torch.float32)

    def encode_gail_features(self, patient: dict) -> torch.Tensor:
        """Encode features for the Gail model."""
        from screenroute.risk.gail_model import GailRiskModel

        values = []
        for feat in GailRiskModel.INPUT_FEATURES:
            raw = patient.get(feat, 0.0)
            if feat in self.config.continuous_features:
                values.append(self._normalize_continuous(float(raw), feat))
            else:
                values.append(float(raw))
        return torch.tensor(values, dtype=torch.float32)

    def encode_tyrer_cuzick_features(self, patient: dict) -> torch.Tensor:
        """Encode features for the Tyrer-Cuzick model."""
        from screenroute.risk.tyrer_cuzick_model import TyrerCuzickModel

        values = []
        for feat in TyrerCuzickModel.INPUT_FEATURES:
            raw = patient.get(feat, 0.0)
            if feat in self.config.continuous_features:
                values.append(self._normalize_continuous(float(raw), feat))
            else:
                values.append(float(raw))
        return torch.tensor(values, dtype=torch.float32)

    def encode_all(self, patient: dict) -> dict[str, torch.Tensor]:
        """Encode patient features for all risk models."""
        return {
            "bcsc": self.encode_bcsc_features(patient),
            "gail": self.encode_gail_features(patient),
            "tyrer_cuzick": self.encode_tyrer_cuzick_features(patient),
        }

    def impute_missing(self, patient: dict) -> dict:
        """Impute missing values with population medians."""
        defaults = {
            "age": 55, "bmi": 27.0, "age_at_menarche": 12,
            "age_at_first_birth": 25, "menopausal_status": 0,
            "breast_density": 2, "first_degree_relatives": 0,
            "prior_biopsy": 0, "race_ethnicity": 0,
            "hrt_use": 0, "hrt_type": 0, "hrt_duration_years": 0,
            "second_degree_count": 0, "first_degree_count": 0,
            "youngest_relative_dx_age": 0, "bilateral_family": 0,
            "ovarian_cancer_family": 0, "prior_biopsy_count": 0,
            "num_prior_biopsies": 0, "atypical_hyperplasia": 0,
            "lcis": 0, "brca_tested": 0, "brca_status": 0,
        }
        result = dict(defaults)
        result.update({k: v for k, v in patient.items() if v is not None})
        return result
