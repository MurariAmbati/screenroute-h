# made by murari ambati
"""Synthetic data generator for ScreenRoute demo and testing.

Generates clinically realistic synthetic patients, screening histories,
and imaging metadata using domain knowledge about breast cancer epidemiology.
"""

from __future__ import annotations

import json
import logging
import random
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)


@dataclass
class SyntheticConfig:
    """Configuration for synthetic data generation."""
    num_patients: int = 500
    min_age: int = 30
    max_age: int = 80
    years_of_history: int = 10
    cancer_prevalence: float = 0.005
    high_risk_fraction: float = 0.15
    dense_breast_fraction: float = 0.40
    output_dir: Path = Path("data/fixtures")
    seed: int = 42


class SyntheticDataGenerator:
    """Generate clinically realistic synthetic screening data."""

    RACE_DISTRIBUTION = {
        "white": 0.60, "black": 0.13, "hispanic": 0.12,
        "asian": 0.06, "other": 0.09,
    }

    DENSITY_BY_AGE = {
        (30, 40): {"a": 0.05, "b": 0.25, "c": 0.45, "d": 0.25},
        (40, 50): {"a": 0.10, "b": 0.35, "c": 0.40, "d": 0.15},
        (50, 60): {"a": 0.15, "b": 0.40, "c": 0.35, "d": 0.10},
        (60, 70): {"a": 0.20, "b": 0.45, "c": 0.28, "d": 0.07},
        (70, 80): {"a": 0.25, "b": 0.45, "c": 0.25, "d": 0.05},
    }

    BIRADS_NORMAL = {1: 0.10, 2: 0.52, 0: 0.08, 3: 0.02}
    BIRADS_CANCER = {0: 0.10, 4: 0.55, 5: 0.30, 3: 0.05}

    def __init__(self, config: SyntheticConfig | None = None):
        self.config = config or SyntheticConfig()
        self.rng = random.Random(self.config.seed)
        self.config.output_dir.mkdir(parents=True, exist_ok=True)

    def generate_patient(self, patient_id: int) -> dict[str, Any]:
        """Generate a single synthetic patient."""
        age = self.rng.randint(self.config.min_age, self.config.max_age)
        race = self._weighted_choice(self.RACE_DISTRIBUTION)
        density = self._get_density_for_age(age)
        is_high_risk = self.rng.random() < self.config.high_risk_fraction

        patient = {
            "patient_id": f"SYN-{patient_id:06d}",
            "age": age,
            "sex": "female",
            "race_ethnicity": race,
            "bmi": round(self.rng.gauss(27, 6), 1),
            "family_history_first_degree": self._generate_family_history(is_high_risk),
            "prior_biopsies": max(0, self.rng.gauss(0.5, 0.8).__int__()) if is_high_risk else 0,
            "breast_density": density,
            "menopause_status": "post" if age > 52 else ("peri" if age > 48 else "pre"),
            "brca1_carrier": self.rng.random() < 0.003 if is_high_risk else False,
            "brca2_carrier": self.rng.random() < 0.005 if is_high_risk else False,
            "hrt_use": self.rng.random() < 0.15 if age > 50 else False,
            "lifetime_risk": self._estimate_risk(age, is_high_risk, density),
            "risk_category": "high" if is_high_risk else "average",
        }
        return patient

    def generate_screening_history(self, patient: dict[str, Any]) -> list[dict[str, Any]]:
        """Generate realistic screening history for a patient."""
        history = []
        current_age = patient["age"]
        screening_start = max(40, current_age - self.config.years_of_history)
        has_cancer = self.rng.random() < self.config.cancer_prevalence * self.config.years_of_history

        cancer_age = self.rng.randint(screening_start + 2, current_age) if has_cancer else None
        exam_age = screening_start

        while exam_age <= current_age:
            is_cancer_detected = cancer_age is not None and exam_age == cancer_age

            if is_cancer_detected:
                birads = self._weighted_choice(self.BIRADS_CANCER)
            else:
                birads = self._weighted_choice(self.BIRADS_NORMAL)

            exam = {
                "patient_id": patient["patient_id"],
                "exam_age": exam_age,
                "exam_year": 2024 - (current_age - exam_age),
                "modality": "mammogram",
                "assessment": birads,
                "breast_density": patient["breast_density"],
                "callback": birads == 0,
                "biopsy_performed": birads >= 4 or (birads == 0 and self.rng.random() < 0.3),
                "cancer_detected": is_cancer_detected,
                "interval_cancer": False,
            }

            if exam["biopsy_performed"] and not is_cancer_detected:
                exam["biopsy_result"] = "benign"

            if is_cancer_detected:
                exam["biopsy_result"] = "malignant"
                exam["cancer_type"] = self.rng.choice(["invasive_ductal", "invasive_lobular", "dcis"])
                exam["stage"] = self.rng.choice(["I", "IIA", "IIB"]) if exam["cancer_type"] != "dcis" else "0"

            history.append(exam)

            # Interval: 1 year for high risk, 2 for average, some adherence noise
            if patient["risk_category"] == "high":
                interval = 1
            else:
                interval = self.rng.choice([1, 2, 2, 2])  # Most do biennial

            # Skip some due to non-adherence
            if self.rng.random() < 0.15:
                interval += self.rng.randint(1, 3)

            exam_age += interval

        return history

    def generate_all(self) -> dict[str, Any]:
        """Generate complete synthetic dataset."""
        patients = []
        all_histories = []

        for i in range(self.config.num_patients):
            patient = self.generate_patient(i)
            patients.append(patient)
            history = self.generate_screening_history(patient)
            all_histories.extend(history)

        logger.info("Generated %d patients, %d screening records", len(patients), len(all_histories))

        # Save
        patients_path = self.config.output_dir / "synthetic_patients.json"
        with open(patients_path, "w", encoding="utf-8") as f:
            json.dump(patients, f, indent=2)

        histories_path = self.config.output_dir / "synthetic_histories.json"
        with open(histories_path, "w", encoding="utf-8") as f:
            json.dump(all_histories, f, indent=2)

        return {"patients": patients, "histories": all_histories}

    def _get_density_for_age(self, age: int) -> str:
        for (lo, hi), dist in self.DENSITY_BY_AGE.items():
            if lo <= age < hi:
                return self._weighted_choice(dist)
        return self._weighted_choice({"a": 0.2, "b": 0.4, "c": 0.3, "d": 0.1})

    def _generate_family_history(self, high_risk: bool) -> int:
        if high_risk:
            return self.rng.choices([0, 1, 2, 3], weights=[0.2, 0.4, 0.3, 0.1])[0]
        return self.rng.choices([0, 1, 2], weights=[0.7, 0.25, 0.05])[0]

    def _estimate_risk(self, age: int, high_risk: bool, density: str) -> float:
        """Rough lifetime risk estimate for synthetic data."""
        base = 0.12
        if high_risk:
            base *= 2.5
        if density in ("c", "d"):
            base *= 1.5
        if age > 60:
            base *= 1.2
        return min(round(base, 3), 0.85)

    def _weighted_choice(self, weights: dict[str, float]) -> str:
        keys = list(weights.keys())
        vals = list(weights.values())
        return self.rng.choices(keys, weights=vals)[0]
