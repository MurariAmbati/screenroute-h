# made by murari ambati
"""
Microsimulation engine for population-level screening analysis.

Simulates individual-level life histories for large populations
to estimate aggregate outcomes: cancers detected, deaths averted,
overdiagnosis, QALYs, and cost-effectiveness ratios.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import numpy as np


@dataclass
class LifeHistory:
    """Complete life history for one simulated individual."""
    individual_id: int
    birth_year: int
    sex: str = "F"
    race: str = "white"
    alive: bool = True
    age_at_death: float | None = None
    cause_of_death: str | None = None

    # Cancer states
    has_cancer: bool = False
    cancer_onset_age: float | None = None
    cancer_detected_age: float | None = None
    cancer_stage: str | None = None
    cancer_detected_by: str | None = None  # screening vs. clinical
    overdiagnosed: bool = False

    # Screening
    screenings: list[dict] = field(default_factory=list)
    false_positives: int = 0
    biopsies: int = 0
    total_radiation_msv: float = 0.0
    total_cost_usd: float = 0.0

    # QALYs
    life_years: float = 0.0
    quality_adjusted_life_years: float = 0.0


@dataclass
class MicrosimulationResults:
    n_individuals: int = 0
    cancers_developed: int = 0
    screen_detected: int = 0
    clinically_detected: int = 0
    interval_cancers: int = 0
    overdiagnosis_count: int = 0
    overdiagnosis_rate: float = 0.0
    deaths_breast_cancer: int = 0
    deaths_other: int = 0
    deaths_averted: int = 0
    total_screenings: int = 0
    total_false_positives: int = 0
    total_biopsies: int = 0
    total_radiation_msv: float = 0.0
    total_cost_usd: float = 0.0
    total_qalys: float = 0.0
    mean_qalys: float = 0.0
    cost_per_qaly: float = 0.0
    cost_per_cancer_detected: float = 0.0
    number_needed_to_screen: float = 0.0
    stage_distribution: dict[str, int] = field(default_factory=dict)


LIFE_TABLE = {
    40: 0.001, 45: 0.0015, 50: 0.0025, 55: 0.004, 60: 0.007,
    65: 0.012, 70: 0.020, 75: 0.035, 80: 0.060, 85: 0.100, 90: 0.180,
}

BREAST_CANCER_INCIDENCE = {
    30: 0.0004, 35: 0.0007, 40: 0.0015, 45: 0.0022, 50: 0.0029,
    55: 0.0035, 60: 0.0038, 65: 0.0040, 70: 0.0042, 75: 0.0043, 80: 0.0040,
}


class MicrosimulationEngine:
    """
    Individual-level life-history microsimulation.
    
    Generates complete life histories for a synthetic population,
    simulating cancer development, screening detection, treatment,
    and death from all causes. Used for ICER calculations and
    policy cost-effectiveness analysis.
    """

    def __init__(self, seed: int = 42):
        self.rng = np.random.RandomState(seed)

    def run(
        self,
        n_individuals: int = 100000,
        policy: dict | None = None,
        start_year: int = 2024,
        horizon_years: int = 30,
    ) -> MicrosimulationResults:
        if policy is None:
            policy = {
                "start_age": 50, "stop_age": 74,
                "interval_months": 24, "modality": "mammography",
            }

        histories = []
        for i in range(n_individuals):
            birth_year = start_year - int(self.rng.uniform(30, 80))
            history = self._simulate_individual(
                individual_id=i,
                birth_year=birth_year,
                start_year=start_year,
                horizon=horizon_years,
                policy=policy,
            )
            histories.append(history)

        return self._aggregate(histories, policy)

    def _simulate_individual(
        self,
        individual_id: int,
        birth_year: int,
        start_year: int,
        horizon: int,
        policy: dict,
    ) -> LifeHistory:
        history = LifeHistory(
            individual_id=individual_id,
            birth_year=birth_year,
        )

        start_age = policy.get("start_age", 50)
        stop_age = policy.get("stop_age", 74)
        interval = policy.get("interval_months", 24) / 12
        modality = policy.get("modality", "mammography")

        base_age = start_year - birth_year
        cancer_onset_age = None

        for year in range(horizon):
            current_age = base_age + year

            if not history.alive or current_age > 100:
                break

            # All-cause mortality
            age_bin = min(90, 5 * (current_age // 5))
            mortality_rate = LIFE_TABLE.get(age_bin, 0.001)
            if self.rng.random() < mortality_rate:
                history.alive = False
                history.age_at_death = current_age
                history.cause_of_death = "other"
                break

            # Cancer onset
            if not history.has_cancer and cancer_onset_age is None:
                incidence_bin = min(80, 5 * (current_age // 5))
                inc_rate = BREAST_CANCER_INCIDENCE.get(incidence_bin, 0.001)
                if self.rng.random() < inc_rate:
                    cancer_onset_age = current_age
                    history.has_cancer = True
                    history.cancer_onset_age = cancer_onset_age

            # Screening
            if start_age <= current_age <= stop_age:
                years_eligible = current_age - start_age
                if years_eligible >= 0 and years_eligible % interval < 1:
                    history.screenings.append({"age": current_age, "modality": modality})
                    history.total_radiation_msv += 0.4
                    history.total_cost_usd += 250  # screening cost

                    # Detection
                    if cancer_onset_age and current_age >= cancer_onset_age and not history.cancer_detected_age:
                        sensitivity = 0.87
                        if self.rng.random() < sensitivity:
                            history.cancer_detected_age = current_age
                            history.cancer_detected_by = "screening"
                            years_preclinical = current_age - cancer_onset_age
                            if years_preclinical < 1:
                                history.cancer_stage = "I"
                            elif years_preclinical < 3:
                                history.cancer_stage = "II"
                            else:
                                history.cancer_stage = "III"

                            history.total_cost_usd += 50000  # treatment
                    elif not history.has_cancer:
                        # False positive
                        if self.rng.random() < 0.10:
                            history.false_positives += 1
                            history.total_cost_usd += 500
                            if self.rng.random() < 0.15:
                                history.biopsies += 1
                                history.total_cost_usd += 2000

            # Clinical detection (symptomatic)
            if cancer_onset_age and current_age >= cancer_onset_age + 3 and not history.cancer_detected_age:
                if self.rng.random() < 0.5:
                    history.cancer_detected_age = current_age
                    history.cancer_detected_by = "clinical"
                    history.cancer_stage = "III"
                    history.total_cost_usd += 80000

            # QALYs
            qaly_this_year = 1.0
            if history.cancer_detected_age:
                if history.cancer_stage == "I":
                    qaly_this_year = 0.95
                elif history.cancer_stage == "II":
                    qaly_this_year = 0.85
                else:
                    qaly_this_year = 0.65

            history.life_years += 1.0
            history.quality_adjusted_life_years += qaly_this_year

        return history

    def _aggregate(self, histories: list[LifeHistory], policy: dict) -> MicrosimulationResults:
        results = MicrosimulationResults(n_individuals=len(histories))

        for h in histories:
            if h.has_cancer:
                results.cancers_developed += 1
            if h.cancer_detected_by == "screening":
                results.screen_detected += 1
            elif h.cancer_detected_by == "clinical":
                results.clinically_detected += 1

            results.total_screenings += len(h.screenings)
            results.total_false_positives += h.false_positives
            results.total_biopsies += h.biopsies
            results.total_radiation_msv += h.total_radiation_msv
            results.total_cost_usd += h.total_cost_usd
            results.total_qalys += h.quality_adjusted_life_years

            if h.cancer_stage:
                results.stage_distribution[h.cancer_stage] = (
                    results.stage_distribution.get(h.cancer_stage, 0) + 1
                )

        n = len(histories)
        results.mean_qalys = results.total_qalys / n if n else 0
        results.cost_per_qaly = (
            results.total_cost_usd / results.total_qalys if results.total_qalys else 0
        )
        results.cost_per_cancer_detected = (
            results.total_cost_usd / max(results.screen_detected, 1)
        )
        results.number_needed_to_screen = (
            results.total_screenings / max(results.screen_detected, 1)
        )

        return results
