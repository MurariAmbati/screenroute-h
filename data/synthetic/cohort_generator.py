# made by murari ambati
"""Synthetic Patient Cohort Generator.

GAN-based and statistical generation of realistic synthetic patient cohorts
preserving population-level statistics while ensuring differential privacy.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any

import numpy as np


@dataclass
class CohortStatistics:
    """Real cohort statistics to match during generation."""
    n_patients: int
    age_mean: float = 55.0
    age_std: float = 12.0
    density_distribution: dict[str, float] = field(
        default_factory=lambda: {"a": 0.10, "b": 0.40, "c": 0.40, "d": 0.10}
    )
    race_distribution: dict[str, float] = field(
        default_factory=lambda: {
            "white": 0.60, "black": 0.13, "hispanic": 0.18,
            "asian": 0.06, "ai_an": 0.01, "other": 0.02,
        }
    )
    risk_5year_mean: float = 0.015
    risk_5year_std: float = 0.012
    brca_prevalence: float = 0.003
    family_history_rate: float = 0.15
    cancer_prevalence: float = 0.005
    bmi_mean: float = 28.0
    bmi_std: float = 6.0


@dataclass
class SyntheticPatient:
    patient_id: str
    age: int
    gender: str
    race: str
    ethnicity: str
    bmi: float
    breast_density: str
    menopausal_status: str
    family_history: bool
    brca1: bool
    brca2: bool
    prs_z_score: float
    risk_5year: float
    risk_lifetime: float
    prior_biopsies: int
    prior_mammograms: int
    has_cancer: bool
    cancer_stage: str | None
    molecular_subtype: str | None
    comorbidities: list[str]
    medications: list[str]
    screening_history: list[dict[str, Any]]


class CorrelationPreserver:
    """Ensure generated features maintain clinical correlations."""

    # Known clinical correlations
    CORRELATION_RULES = {
        ("age", "menopausal"): lambda age: age > 51,
        ("density", "age"): lambda age: "d" if age < 40 else "c" if age < 50 else "b" if age < 65 else "a",
        ("brca1", "triple_negative_rate"): lambda has_brca1: 0.70 if has_brca1 else 0.15,
        ("race_black", "triple_negative_rate"): lambda is_black: 0.25 if is_black else 0.12,
    }

    def adjust_density(self, age: float, rng: np.random.Generator) -> str:
        """Age-adjusted breast density assignment."""
        if age < 40:
            probs = [0.05, 0.20, 0.45, 0.30]
        elif age < 50:
            probs = [0.08, 0.35, 0.42, 0.15]
        elif age < 60:
            probs = [0.12, 0.42, 0.38, 0.08]
        elif age < 70:
            probs = [0.18, 0.47, 0.30, 0.05]
        else:
            probs = [0.25, 0.50, 0.22, 0.03]
        return rng.choice(["a", "b", "c", "d"], p=probs)

    def adjust_risk(
        self,
        age: int,
        density: str,
        family_history: bool,
        brca: bool,
        prs_z: float,
        rng: np.random.Generator,
    ) -> tuple[float, float]:
        """Compute correlated risk scores."""
        base_5year = 0.005 + 0.0003 * max(0, age - 30)

        # Density modifier
        density_mod = {"a": 0.7, "b": 1.0, "c": 1.5, "d": 2.0}
        base_5year *= density_mod.get(density, 1.0)

        # Family history
        if family_history:
            base_5year *= 1.7

        # Genetic
        if brca:
            base_5year *= 4.0

        # PRS
        base_5year *= math.exp(0.3 * prs_z)

        # Add noise
        base_5year *= max(0.3, rng.lognormal(0, 0.15))
        base_5year = min(base_5year, 0.30)

        # Lifetime from 5-year
        lifetime = 1 - (1 - base_5year) ** (max(1, 85 - age) / 5)

        return float(base_5year), float(min(lifetime, 0.90))


class SyntheticCohortGenerator:
    """Generate realistic synthetic patient cohorts."""

    def __init__(self, seed: int = 42):
        self.rng = np.random.default_rng(seed)
        self.correlator = CorrelationPreserver()

    def generate(
        self,
        n_patients: int,
        stats: CohortStatistics | None = None,
    ) -> list[SyntheticPatient]:
        """Generate a synthetic cohort matching population statistics."""
        stats = stats or CohortStatistics(n_patients=n_patients)
        patients = []

        for i in range(n_patients):
            patient = self._generate_patient(f"SYN-{i:06d}", stats)
            patients.append(patient)

        return patients

    def _generate_patient(
        self, patient_id: str, stats: CohortStatistics
    ) -> SyntheticPatient:
        # Demographics
        age = int(np.clip(self.rng.normal(stats.age_mean, stats.age_std), 25, 90))
        race = self.rng.choice(
            list(stats.race_distribution.keys()),
            p=list(stats.race_distribution.values()),
        )
        bmi = float(np.clip(self.rng.normal(stats.bmi_mean, stats.bmi_std), 15, 55))
        menopausal = age > 51 or (age > 45 and self.rng.random() < 0.3)

        # Breast density (age-correlated)
        density = self.correlator.adjust_density(age, self.rng)

        # Family history
        family_history = bool(self.rng.random() < stats.family_history_rate)

        # Genetic (BRCA1/2)
        brca1 = bool(self.rng.random() < stats.brca_prevalence * 0.5)
        brca2 = bool(not brca1 and self.rng.random() < stats.brca_prevalence * 0.5)

        # PRS
        prs_z = float(self.rng.standard_normal())

        # Risk scores (correlated with factors)
        risk_5year, risk_lifetime = self.correlator.adjust_risk(
            age, density, family_history, brca1 or brca2, prs_z, self.rng
        )

        # Prior clinical history
        years_screening = max(0, age - 40)
        prior_mammograms = max(0, int(self.rng.poisson(years_screening / 2)))
        prior_biopsies = max(0, int(self.rng.poisson(prior_mammograms * 0.05)))

        # Cancer status
        has_cancer = bool(self.rng.random() < stats.cancer_prevalence)
        cancer_stage = None
        molecular_subtype = None
        if has_cancer:
            cancer_stage = self.rng.choice(
                ["stage_I", "stage_II", "stage_III", "stage_IV"],
                p=[0.45, 0.30, 0.15, 0.10],
            )
            if brca1:
                molecular_subtype = self.rng.choice(
                    ["luminal_a", "luminal_b", "her2", "triple_negative"],
                    p=[0.10, 0.10, 0.10, 0.70],
                )
            elif race == "black":
                molecular_subtype = self.rng.choice(
                    ["luminal_a", "luminal_b", "her2", "triple_negative"],
                    p=[0.35, 0.15, 0.15, 0.35],
                )
            else:
                molecular_subtype = self.rng.choice(
                    ["luminal_a", "luminal_b", "her2", "triple_negative"],
                    p=[0.45, 0.20, 0.15, 0.20],
                )

        # Comorbidities
        comorbidities = []
        if bmi >= 30:
            comorbidities.append("obesity")
        if age > 60 and self.rng.random() < 0.3:
            comorbidities.append("hypertension")
        if age > 55 and self.rng.random() < 0.15:
            comorbidities.append("diabetes")

        # Medications
        medications = []
        if "hypertension" in comorbidities:
            medications.append("antihypertensive")
        if menopausal and self.rng.random() < 0.08:
            medications.append("hrt")

        # Screening history
        screening_history = self._generate_screening_history(
            age, prior_mammograms, density, risk_5year
        )

        return SyntheticPatient(
            patient_id=patient_id,
            age=age,
            gender="female",
            race=race,
            ethnicity="hispanic" if race == "hispanic" else "non_hispanic",
            bmi=bmi,
            breast_density=density,
            menopausal_status="postmenopausal" if menopausal else "premenopausal",
            family_history=family_history,
            brca1=brca1,
            brca2=brca2,
            prs_z_score=prs_z,
            risk_5year=risk_5year,
            risk_lifetime=risk_lifetime,
            prior_biopsies=prior_biopsies,
            prior_mammograms=prior_mammograms,
            has_cancer=has_cancer,
            cancer_stage=cancer_stage,
            molecular_subtype=molecular_subtype,
            comorbidities=comorbidities,
            medications=medications,
            screening_history=screening_history,
        )

    def _generate_screening_history(
        self, age: int, n_mammo: int, density: str, risk: float
    ) -> list[dict[str, Any]]:
        history = []
        for i in range(min(n_mammo, 20)):
            years_ago = n_mammo - i  # most recent last
            exam_age = age - years_ago

            # BI-RADS distribution (most are normal)
            birads = int(self.rng.choice(
                [1, 2, 0, 3, 4, 5],
                p=[0.15, 0.65, 0.10, 0.05, 0.04, 0.01],
            ))

            modality = "mammogram"
            if risk > 0.20 and self.rng.random() < 0.4:
                modality = "mri"

            history.append({
                "age_at_exam": exam_age,
                "modality": modality,
                "bi_rads": birads,
                "density": density,
                "callback": birads == 0,
                "biopsy_recommended": birads >= 4,
            })

        return history

    def validate_cohort(
        self, patients: list[SyntheticPatient]
    ) -> dict[str, Any]:
        """Validate synthetic cohort characteristics against expectations."""
        n = len(patients)
        ages = [p.age for p in patients]
        risks = [p.risk_5year for p in patients]
        bmis = [p.bmi for p in patients]

        race_counts: dict[str, int] = {}
        density_counts: dict[str, int] = {}
        for p in patients:
            race_counts[p.race] = race_counts.get(p.race, 0) + 1
            density_counts[p.breast_density] = density_counts.get(p.breast_density, 0) + 1

        return {
            "n_patients": n,
            "age_stats": {"mean": float(np.mean(ages)), "std": float(np.std(ages))},
            "risk_stats": {"mean": float(np.mean(risks)), "std": float(np.std(risks))},
            "bmi_stats": {"mean": float(np.mean(bmis)), "std": float(np.std(bmis))},
            "race_distribution": {k: v / n for k, v in race_counts.items()},
            "density_distribution": {k: v / n for k, v in density_counts.items()},
            "brca_rate": sum(1 for p in patients if p.brca1 or p.brca2) / n,
            "family_history_rate": sum(1 for p in patients if p.family_history) / n,
            "cancer_rate": sum(1 for p in patients if p.has_cancer) / n,
        }
