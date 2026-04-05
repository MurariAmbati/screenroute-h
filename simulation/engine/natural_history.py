# made by murari ambati
"""Natural history model for breast cancer progression.

Simulates the latent cancer process: initiation, growth, detectability,
clinical presentation, and stage at detection. Used as the ground truth
generative process in Monte Carlo simulations.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import IntEnum
from typing import Any

import numpy as np


class CancerStage(IntEnum):
    NONE = 0
    DCIS = 1
    STAGE_I = 2
    STAGE_IIA = 3
    STAGE_IIB = 4
    STAGE_III = 5
    STAGE_IV = 6


@dataclass
class NaturalHistoryParams:
    """Parameters for the natural history model."""
    # Incidence
    base_annual_incidence: float = 0.002     # ~2 per 1000 per year
    incidence_age_slope: float = 0.0001      # Increases with age

    # Growth dynamics
    mean_sojourn_time_years: float = 3.5     # Mean pre-clinical detectable period
    sojourn_time_std: float = 1.5
    growth_rate_mean: float = 0.1            # Tumor doubling time proxy
    growth_rate_std: float = 0.05

    # Detectability
    sensitivity_by_density: dict[int, float] = None  # BI-RADS density → sensitivity
    sensitivity_by_stage: dict[CancerStage, float] = None

    def __post_init__(self):
        if self.sensitivity_by_density is None:
            self.sensitivity_by_density = {
                1: 0.90,  # Almost entirely fatty
                2: 0.85,  # Scattered fibroglandular
                3: 0.75,  # Heterogeneously dense
                4: 0.60,  # Extremely dense
            }
        if self.sensitivity_by_stage is None:
            self.sensitivity_by_stage = {
                CancerStage.DCIS: 0.70,
                CancerStage.STAGE_I: 0.85,
                CancerStage.STAGE_IIA: 0.90,
                CancerStage.STAGE_IIB: 0.92,
                CancerStage.STAGE_III: 0.95,
                CancerStage.STAGE_IV: 0.98,
            }


@dataclass
class CancerState:
    """Hidden cancer state for a simulated patient."""
    has_cancer: bool = False
    stage: CancerStage = CancerStage.NONE
    time_since_onset: float = 0.0          # Years since cancer initiated
    detectable: bool = False
    sojourn_time: float = 0.0              # Individual's sojourn time
    tumor_size_mm: float = 0.0
    grade: int = 0                          # 1-3
    onset_age: float = 0.0


class NaturalHistoryModel:
    """Simulates the natural history of breast cancer."""

    def __init__(self, params: NaturalHistoryParams | None = None, seed: int = 42):
        self.params = params or NaturalHistoryParams()
        self.rng = np.random.RandomState(seed)

    def step(
        self,
        cancer_state: CancerState,
        patient_age: float,
        risk_multiplier: float = 1.0,
        dt_years: float = 1.0,
    ) -> CancerState:
        """Advance the cancer state by dt_years."""
        state = CancerState(
            has_cancer=cancer_state.has_cancer,
            stage=cancer_state.stage,
            time_since_onset=cancer_state.time_since_onset,
            detectable=cancer_state.detectable,
            sojourn_time=cancer_state.sojourn_time,
            tumor_size_mm=cancer_state.tumor_size_mm,
            grade=cancer_state.grade,
            onset_age=cancer_state.onset_age,
        )

        if not state.has_cancer:
            # Check for cancer initiation
            annual_rate = (
                self.params.base_annual_incidence
                + self.params.incidence_age_slope * patient_age
            ) * risk_multiplier

            if self.rng.random() < annual_rate * dt_years:
                state.has_cancer = True
                state.stage = CancerStage.DCIS
                state.onset_age = patient_age
                state.time_since_onset = 0
                state.sojourn_time = max(
                    0.5,
                    self.rng.normal(self.params.mean_sojourn_time_years, self.params.sojourn_time_std),
                )
                state.grade = self.rng.choice([1, 2, 3], p=[0.2, 0.5, 0.3])
        else:
            # Progress existing cancer
            state.time_since_onset += dt_years

            # Stage progression
            if state.time_since_onset > state.sojourn_time * 0.3 and state.stage < CancerStage.STAGE_I:
                state.stage = CancerStage.STAGE_I
            if state.time_since_onset > state.sojourn_time * 0.6 and state.stage < CancerStage.STAGE_IIA:
                state.stage = CancerStage.STAGE_IIA
            if state.time_since_onset > state.sojourn_time and state.stage < CancerStage.STAGE_IIB:
                state.stage = CancerStage.STAGE_IIB

            # Tumor growth (exponential)
            if state.tumor_size_mm == 0:
                state.tumor_size_mm = 1.0
            growth = self.params.growth_rate_mean + self.rng.normal(0, self.params.growth_rate_std)
            state.tumor_size_mm *= np.exp(growth * dt_years)

            # Detectability
            state.detectable = state.time_since_onset >= state.sojourn_time * 0.2

        return state

    def screen(
        self,
        cancer_state: CancerState,
        breast_density: int = 2,
        modality: str = "mammography",
    ) -> dict[str, Any]:
        """Simulate a screening exam on a patient."""
        if not cancer_state.has_cancer or not cancer_state.detectable:
            # No cancer or not yet detectable
            fp_rate = 0.10 if breast_density >= 3 else 0.05
            false_positive = self.rng.random() < fp_rate
            return {
                "cancer_detected": False,
                "false_positive": false_positive,
                "birads": 1 if not false_positive else self.rng.choice([0, 3, 4]),
            }

        # Cancer present and detectable
        sensitivity = self.params.sensitivity_by_density.get(breast_density, 0.80)
        stage_sensitivity = self.params.sensitivity_by_stage.get(cancer_state.stage, 0.80)
        combined_sensitivity = 1 - (1 - sensitivity) * (1 - stage_sensitivity)

        if modality == "mri":
            combined_sensitivity = min(combined_sensitivity + 0.10, 0.99)
        elif modality == "ultrasound":
            combined_sensitivity = min(combined_sensitivity + 0.05, 0.95)

        detected = self.rng.random() < combined_sensitivity

        return {
            "cancer_detected": detected,
            "false_positive": False,
            "birads": 5 if detected else self.rng.choice([1, 2, 3]),
            "stage_at_detection": cancer_state.stage.name if detected else None,
            "tumor_size_mm": cancer_state.tumor_size_mm if detected else None,
        }
