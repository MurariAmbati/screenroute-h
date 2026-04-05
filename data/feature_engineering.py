# made by murari ambati
"""Advanced feature engineering for breast cancer screening risk models."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any

import numpy as np


class FeatureCategory(str, Enum):
    DEMOGRAPHIC = "demographic"
    CLINICAL = "clinical"
    GENETIC = "genetic"
    IMAGING = "imaging"
    TEMPORAL = "temporal"
    INTERACTION = "interaction"
    DERIVED = "derived"


@dataclass
class FeatureDefinition:
    name: str
    category: FeatureCategory
    dtype: str
    description: str
    source_columns: list[str]
    imputation_strategy: str = "median"
    normalization: str = "standard"
    clinical_range: tuple[float, float] | None = None


BREAST_CANCER_FEATURES: list[FeatureDefinition] = [
    FeatureDefinition("age_at_screening", FeatureCategory.DEMOGRAPHIC, "float", "Age at screening in years", ["date_of_birth", "screening_date"], clinical_range=(18, 100)),
    FeatureDefinition("bmi", FeatureCategory.CLINICAL, "float", "Body mass index", ["height_cm", "weight_kg"], clinical_range=(15, 60)),
    FeatureDefinition("breast_density_numeric", FeatureCategory.IMAGING, "int", "BI-RADS density (1-4)", ["breast_density"], clinical_range=(1, 4)),
    FeatureDefinition("family_risk_score", FeatureCategory.GENETIC, "float", "Composite family risk score", ["first_degree_relatives", "second_degree_relatives", "ages_at_diagnosis"]),
    FeatureDefinition("screening_adherence", FeatureCategory.TEMPORAL, "float", "Ratio of attended vs recommended screenings", ["screening_history"]),
    FeatureDefinition("gail_5y_risk", FeatureCategory.DERIVED, "float", "Gail model 5-year risk", ["age", "menarche", "first_birth", "biopsies", "family_history"]),
    FeatureDefinition("tyrer_cuzick_lifetime", FeatureCategory.DERIVED, "float", "Tyrer-Cuzick lifetime risk", ["age", "family_history", "genetic", "hormonal"]),
    FeatureDefinition("time_since_last_screening", FeatureCategory.TEMPORAL, "float", "Months since last screening", ["screening_dates"]),
    FeatureDefinition("density_age_interaction", FeatureCategory.INTERACTION, "float", "Breast density x age interaction", ["breast_density", "age"]),
    FeatureDefinition("genetic_risk_modifier", FeatureCategory.GENETIC, "float", "Combined genetic risk modifier", ["brca1", "brca2", "atm", "chek2", "palb2", "prs"]),
]


class FeatureEngineer:
    """Automated feature engineering pipeline for breast cancer screening."""

    def __init__(self, features: list[FeatureDefinition] | None = None):
        self.features = features or BREAST_CANCER_FEATURES
        self.fitted = False
        self.stats: dict[str, dict[str, float]] = {}

    def fit(self, data: dict[str, np.ndarray]) -> "FeatureEngineer":
        for feat in self.features:
            if feat.name in data:
                values = data[feat.name].astype(float)
                valid = values[~np.isnan(values)]
                self.stats[feat.name] = {
                    "mean": float(np.mean(valid)) if len(valid) > 0 else 0.0,
                    "std": float(np.std(valid)) if len(valid) > 0 else 1.0,
                    "median": float(np.median(valid)) if len(valid) > 0 else 0.0,
                    "min": float(np.min(valid)) if len(valid) > 0 else 0.0,
                    "max": float(np.max(valid)) if len(valid) > 0 else 1.0,
                }
        self.fitted = True
        return self

    def transform(self, data: dict[str, np.ndarray]) -> np.ndarray:
        if not self.fitted:
            raise RuntimeError("FeatureEngineer must be fit before transform")

        results: list[np.ndarray] = []
        for feat in self.features:
            if feat.name in data:
                values = data[feat.name].astype(float)
                values = self._impute(values, feat)
                values = self._clip(values, feat)
                values = self._normalize(values, feat)
                results.append(values)

        return np.column_stack(results)

    def _impute(self, values: np.ndarray, feat: FeatureDefinition) -> np.ndarray:
        out = values.copy()
        nans = np.isnan(out)
        if not nans.any():
            return out

        stats = self.stats.get(feat.name, {})
        if feat.imputation_strategy == "median":
            out[nans] = stats.get("median", 0)
        elif feat.imputation_strategy == "mean":
            out[nans] = stats.get("mean", 0)
        elif feat.imputation_strategy == "zero":
            out[nans] = 0.0
        return out

    def _clip(self, values: np.ndarray, feat: FeatureDefinition) -> np.ndarray:
        if feat.clinical_range:
            return np.clip(values, feat.clinical_range[0], feat.clinical_range[1])
        return values

    def _normalize(self, values: np.ndarray, feat: FeatureDefinition) -> np.ndarray:
        stats = self.stats.get(feat.name, {})
        if feat.normalization == "standard":
            std = stats.get("std", 1.0) or 1.0
            return (values - stats.get("mean", 0)) / std
        elif feat.normalization == "minmax":
            mn, mx = stats.get("min", 0), stats.get("max", 1)
            rng = mx - mn if mx != mn else 1.0
            return (values - mn) / rng
        return values

    def compute_interactions(
        self, data: dict[str, np.ndarray]
    ) -> dict[str, np.ndarray]:
        interactions: dict[str, np.ndarray] = {}

        if "breast_density" in data and "age" in data:
            density = data["breast_density"].astype(float)
            age = data["age"].astype(float)
            interactions["density_x_age"] = density * age
            interactions["high_density_young"] = (
                (density >= 3) & (age < 50)
            ).astype(float)

        if "bmi" in data and "hrt_use" in data:
            bmi = data["bmi"].astype(float)
            hrt = data["hrt_use"].astype(float)
            interactions["bmi_x_hrt"] = bmi * hrt

        if "family_history" in data and "genetic_risk" in data:
            fh = data["family_history"].astype(float)
            gr = data["genetic_risk"].astype(float)
            interactions["family_genetic_combined"] = fh + gr * 2.0

        return interactions

    def compute_gail_5y_risk(
        self,
        age: float,
        menarche_age: float,
        first_birth_age: float,
        n_biopsies: int,
        first_degree_relatives: int,
        race: str = "white",
    ) -> float:
        """Simplified Gail model 5-year risk computation."""
        rr = 1.0
        if menarche_age < 12:
            rr *= 1.10
        elif menarche_age > 14:
            rr *= 0.93
        if first_birth_age > 30 or first_birth_age == 0:
            rr *= 1.24
        if n_biopsies >= 2:
            rr *= 1.82
        elif n_biopsies == 1:
            rr *= 1.27
        if first_degree_relatives >= 2:
            rr *= 2.61
        elif first_degree_relatives == 1:
            rr *= 1.80

        base_rates = {
            "white": 0.012, "black": 0.010, "hispanic": 0.009,
            "asian": 0.008, "other": 0.010,
        }
        base = base_rates.get(race, 0.010)
        age_factor = (age - 35) / 50 if age > 35 else 0
        five_year_risk = base * rr * (1 + age_factor) * 5
        return min(five_year_risk, 1.0)


class DataQualityChecker:
    """Automated data quality assessment for screening datasets."""

    def __init__(self):
        self.checks: list[dict[str, Any]] = []

    def run_checks(self, data: dict[str, np.ndarray]) -> list[dict[str, Any]]:
        self.checks = []

        for col_name, values in data.items():
            n = len(values)
            if n == 0:
                self.checks.append({
                    "column": col_name,
                    "check": "empty",
                    "severity": "critical",
                    "message": f"Column '{col_name}' is empty",
                })
                continue

            float_vals = values.astype(float) if values.dtype.kind != "U" else None

            if float_vals is not None:
                missing_rate = np.isnan(float_vals).sum() / n
                if missing_rate > 0.3:
                    self.checks.append({
                        "column": col_name,
                        "check": "missing_data",
                        "severity": "high",
                        "message": f"{missing_rate:.1%} missing values",
                        "value": missing_rate,
                    })

                valid = float_vals[~np.isnan(float_vals)]
                if len(valid) > 10:
                    mean, std = np.mean(valid), np.std(valid)
                    outliers = np.abs(valid - mean) > 4 * std
                    outlier_rate = outliers.sum() / len(valid)
                    if outlier_rate > 0.01:
                        self.checks.append({
                            "column": col_name,
                            "check": "outliers",
                            "severity": "medium",
                            "message": f"{outlier_rate:.2%} outliers (>4 SD)",
                            "value": outlier_rate,
                        })

                unique_ratio = len(np.unique(valid)) / len(valid)
                if unique_ratio < 0.01 and len(valid) > 100:
                    self.checks.append({
                        "column": col_name,
                        "check": "low_variance",
                        "severity": "low",
                        "message": f"Very low unique ratio: {unique_ratio:.4f}",
                        "value": unique_ratio,
                    })

        return self.checks

    def summary(self) -> dict[str, int]:
        from collections import Counter
        severities = Counter(c["severity"] for c in self.checks)
        return dict(severities)
