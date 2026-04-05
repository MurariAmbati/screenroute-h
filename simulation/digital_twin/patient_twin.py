# made by murari ambati
"""Individual Patient Digital Twin Simulation.

Creates a patient-specific digital twin that models their breast cancer
natural history, screening trajectory, and treatment response, enabling
personalized policy optimization through virtual experimentation.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from enum import Enum
from typing import Any

import numpy as np


class TissueState(str, Enum):
    NORMAL = "normal"
    HYPERPLASIA = "hyperplasia"
    ATYPICAL_HYPERPLASIA = "atypical_hyperplasia"
    DCIS = "dcis"
    INVASIVE = "invasive"
    METASTATIC = "metastatic"


class MolecularSubtype(str, Enum):
    LUMINAL_A = "luminal_a"
    LUMINAL_B = "luminal_b"
    HER2_ENRICHED = "her2_enriched"
    TRIPLE_NEGATIVE = "triple_negative"
    NORMAL_LIKE = "normal_like"


@dataclass
class BreastTissueModel:
    """Model of a single breast tissue region's state."""
    state: TissueState = TissueState.NORMAL
    volume_mm3: float = 0.0
    proliferation_rate: float = 0.01  # doublings per month
    detection_threshold_mm: float = 10.0  # mammographic detection size
    molecular_subtype: MolecularSubtype | None = None
    er_positive: bool | None = None
    pr_positive: bool | None = None
    her2_positive: bool | None = None
    grade: int = 0  # 0=N/A, 1-3
    lymph_node_probability: float = 0.0


@dataclass
class PatientPhysiology:
    """Patient's physiological parameters for the digital twin."""
    age: float
    bmi: float = 25.0
    breast_density_fraction: float = 0.5  # 0-1 volumetric density
    estrogen_level: float = 1.0  # relative to population mean
    progesterone_level: float = 1.0
    immune_competence: float = 1.0  # 0-1
    dna_repair_efficiency: float = 1.0  # 0-1
    menopausal: bool = False
    brca1_carrier: bool = False
    brca2_carrier: bool = False
    prs_score: float = 0.0  # standardized polygenic risk score
    family_history_score: float = 0.0  # 0-1


@dataclass
class ScreeningAction:
    time_months: float
    modality: str  # "mammogram", "mri", "ultrasound", "dbt"
    sensitivity: float = 0.85
    specificity: float = 0.90
    cost: float = 200.0


@dataclass
class TwinState:
    """Complete state of the digital twin at a point in time."""
    time_months: float
    age: float
    physiology: PatientPhysiology
    tissue: BreastTissueModel
    screening_history: list[dict[str, Any]] = field(default_factory=list)
    detected: bool = False
    detection_time: float | None = None
    alive: bool = True
    cumulative_radiation_mgy: float = 0.0


class NaturalHistoryModel:
    """Stochastic model of breast cancer natural history."""

    def __init__(self, seed: int = 42):
        self.rng = np.random.default_rng(seed)

        # Base transition rates per month
        self.transition_rates = {
            (TissueState.NORMAL, TissueState.HYPERPLASIA): 0.0002,
            (TissueState.HYPERPLASIA, TissueState.ATYPICAL_HYPERPLASIA): 0.001,
            (TissueState.ATYPICAL_HYPERPLASIA, TissueState.DCIS): 0.005,
            (TissueState.DCIS, TissueState.INVASIVE): 0.008,
            (TissueState.INVASIVE, TissueState.METASTATIC): 0.003,
        }

    def compute_adjusted_rate(
        self, base_rate: float, physiology: PatientPhysiology
    ) -> float:
        """Adjust transition rate based on patient physiology."""
        rate = base_rate

        # Age effect (risk increases with age)
        age_factor = 1.0 + 0.02 * max(0, physiology.age - 40)
        rate *= age_factor

        # Genetic risk
        if physiology.brca1_carrier:
            rate *= 5.0
        elif physiology.brca2_carrier:
            rate *= 3.0
        rate *= 1.0 + 0.5 * physiology.prs_score

        # Hormonal factors
        if not physiology.menopausal:
            rate *= 1.0 + 0.3 * (physiology.estrogen_level - 1.0)

        # Density effect
        rate *= 1.0 + 1.5 * physiology.breast_density_fraction

        # Family history
        rate *= 1.0 + physiology.family_history_score

        # Immune surveillance (protective)
        rate *= 2.0 - physiology.immune_competence

        # DNA repair (protective for BRCA carriers)
        rate *= 2.0 - physiology.dna_repair_efficiency

        return max(rate, 0.0)

    def step(
        self, tissue: BreastTissueModel, physiology: PatientPhysiology, dt_months: float = 1.0
    ) -> BreastTissueModel:
        """Advance tissue state by dt_months."""
        new_tissue = BreastTissueModel(
            state=tissue.state,
            volume_mm3=tissue.volume_mm3,
            proliferation_rate=tissue.proliferation_rate,
            detection_threshold_mm=tissue.detection_threshold_mm,
            molecular_subtype=tissue.molecular_subtype,
            er_positive=tissue.er_positive,
            pr_positive=tissue.pr_positive,
            her2_positive=tissue.her2_positive,
            grade=tissue.grade,
            lymph_node_probability=tissue.lymph_node_probability,
        )

        # Check for state transitions
        states = list(TissueState)
        current_idx = states.index(tissue.state)

        if current_idx < len(states) - 1:
            next_state = states[current_idx + 1]
            key = (tissue.state, next_state)
            if key in self.transition_rates:
                rate = self.compute_adjusted_rate(
                    self.transition_rates[key], physiology
                )
                prob = 1 - math.exp(-rate * dt_months)
                if self.rng.random() < prob:
                    new_tissue.state = next_state

                    # Assign molecular subtype at DCIS onset
                    if next_state == TissueState.DCIS and tissue.molecular_subtype is None:
                        new_tissue.molecular_subtype = self._assign_subtype(physiology)
                        new_tissue.volume_mm3 = 1.0  # initial volume

        # Tumor growth (if cancerous)
        if tissue.state in (TissueState.DCIS, TissueState.INVASIVE, TissueState.METASTATIC):
            growth_rate = tissue.proliferation_rate * dt_months
            new_tissue.volume_mm3 = tissue.volume_mm3 * math.exp(growth_rate)

            # Update lymph node probability based on tumor size
            if tissue.state == TissueState.INVASIVE:
                diameter_mm = (6 * tissue.volume_mm3 / math.pi) ** (1 / 3)
                new_tissue.lymph_node_probability = min(
                    0.9, 0.15 + 0.03 * diameter_mm
                )

        return new_tissue

    def _assign_subtype(self, physiology: PatientPhysiology) -> MolecularSubtype:
        """Assign molecular subtype based on patient characteristics."""
        if physiology.brca1_carrier:
            probs = [0.05, 0.10, 0.05, 0.70, 0.10]
        elif physiology.brca2_carrier:
            probs = [0.50, 0.20, 0.10, 0.10, 0.10]
        elif physiology.age < 40:
            probs = [0.20, 0.20, 0.15, 0.30, 0.15]
        else:
            probs = [0.40, 0.20, 0.15, 0.15, 0.10]

        subtypes = list(MolecularSubtype)
        return self.rng.choice(subtypes, p=probs)


class ScreeningDetectionModel:
    """Model mammographic detection probability."""

    def __init__(self, seed: int = 42):
        self.rng = np.random.default_rng(seed)

    def detection_probability(
        self,
        tissue: BreastTissueModel,
        modality: str,
        density_fraction: float,
    ) -> float:
        """Compute probability of detection given tumor state and imaging modality."""
        if tissue.state in (TissueState.NORMAL, TissueState.HYPERPLASIA):
            return 0.0

        diameter_mm = (6 * max(tissue.volume_mm3, 0.01) / math.pi) ** (1 / 3)

        # Base sensitivity by modality and size
        sensitivities = {
            "mammogram": self._mammogram_sensitivity(diameter_mm, density_fraction),
            "dbt": self._mammogram_sensitivity(diameter_mm, density_fraction) * 1.1,
            "mri": min(0.95, 0.5 + 0.04 * diameter_mm),
            "ultrasound": min(0.85, 0.3 + 0.03 * diameter_mm),
        }
        sensitivity = sensitivities.get(modality, 0.5)

        # DCIS is harder to detect
        if tissue.state == TissueState.DCIS:
            sensitivity *= 0.7

        return min(sensitivity, 0.99)

    def _mammogram_sensitivity(self, diameter_mm: float, density_fraction: float) -> float:
        """Mammographic sensitivity as function of size and density."""
        # Size-based sensitivity (sigmoid curve)
        size_factor = 1 / (1 + math.exp(-0.5 * (diameter_mm - 8)))
        # Density penalty
        density_penalty = 1 - 0.5 * density_fraction
        return min(0.95, size_factor * density_penalty)

    def attempt_detection(
        self,
        tissue: BreastTissueModel,
        modality: str,
        density_fraction: float,
    ) -> tuple[bool, float]:
        prob = self.detection_probability(tissue, modality, density_fraction)
        detected = bool(self.rng.random() < prob)
        return detected, prob


class DigitalTwinSimulator:
    """Run forward simulation of a patient digital twin."""

    def __init__(self, seed: int = 42):
        self.natural_history = NaturalHistoryModel(seed)
        self.detection_model = ScreeningDetectionModel(seed)
        self.rng = np.random.default_rng(seed)

    def create_twin(self, physiology: PatientPhysiology) -> TwinState:
        return TwinState(
            time_months=0.0,
            age=physiology.age,
            physiology=physiology,
            tissue=BreastTissueModel(),
        )

    def simulate(
        self,
        twin: TwinState,
        screening_schedule: list[ScreeningAction],
        horizon_months: int = 360,
        dt_months: float = 1.0,
    ) -> list[TwinState]:
        """Simulate the twin's trajectory over the specified horizon."""
        trajectory: list[TwinState] = [twin]
        current = twin

        screening_times = {
            int(s.time_months): s for s in screening_schedule
        }

        for month in range(1, horizon_months + 1):
            if not current.alive or current.detected:
                break

            t = current.time_months + dt_months

            # Age the patient
            new_physiology = PatientPhysiology(
                age=current.physiology.age + dt_months / 12,
                bmi=current.physiology.bmi,
                breast_density_fraction=self._age_density(
                    current.physiology.breast_density_fraction,
                    current.physiology.age + dt_months / 12,
                ),
                estrogen_level=current.physiology.estrogen_level,
                progesterone_level=current.physiology.progesterone_level,
                immune_competence=current.physiology.immune_competence,
                dna_repair_efficiency=current.physiology.dna_repair_efficiency,
                menopausal=current.physiology.menopausal or (current.physiology.age + dt_months / 12) > 51,
                brca1_carrier=current.physiology.brca1_carrier,
                brca2_carrier=current.physiology.brca2_carrier,
                prs_score=current.physiology.prs_score,
                family_history_score=current.physiology.family_history_score,
            )

            # Advance tissue state
            new_tissue = self.natural_history.step(
                current.tissue, new_physiology, dt_months
            )

            new_state = TwinState(
                time_months=t,
                age=new_physiology.age,
                physiology=new_physiology,
                tissue=new_tissue,
                screening_history=list(current.screening_history),
                detected=False,
                alive=True,
                cumulative_radiation_mgy=current.cumulative_radiation_mgy,
            )

            # Check for screening at this time point
            if month in screening_times:
                action = screening_times[month]
                detected, prob = self.detection_model.attempt_detection(
                    new_tissue, action.modality, new_physiology.breast_density_fraction
                )
                new_state.screening_history.append({
                    "time_months": t,
                    "modality": action.modality,
                    "detected": detected,
                    "detection_probability": prob,
                    "tissue_state": new_tissue.state.value,
                    "tumor_volume_mm3": new_tissue.volume_mm3,
                })

                # Radiation dose from mammography
                if action.modality in ("mammogram", "dbt"):
                    new_state.cumulative_radiation_mgy += 3.7

                if detected:
                    new_state.detected = True
                    new_state.detection_time = t

            # Mortality check for metastatic disease
            if new_tissue.state == TissueState.METASTATIC:
                monthly_mortality = 0.02
                if self.rng.random() < monthly_mortality:
                    new_state.alive = False

            trajectory.append(new_state)
            current = new_state

        return trajectory

    def _age_density(self, density: float, age: float) -> float:
        """Model density decrease with age."""
        if age > 50:
            return max(0.1, density * (1 - 0.005 * (age - 50)))
        return density

    def compare_policies(
        self,
        physiology: PatientPhysiology,
        policies: dict[str, list[ScreeningAction]],
        n_simulations: int = 1000,
        horizon_months: int = 360,
    ) -> dict[str, dict[str, Any]]:
        """Compare multiple screening policies via Monte Carlo simulation."""
        results: dict[str, dict[str, Any]] = {}

        for policy_name, schedule in policies.items():
            detections = []
            stages_at_detection = []
            costs = []
            radiation = []
            alive_at_end = 0

            for sim in range(n_simulations):
                sim_engine = DigitalTwinSimulator(seed=sim)
                twin = sim_engine.create_twin(physiology)
                trajectory = sim_engine.simulate(twin, schedule, horizon_months)
                final = trajectory[-1]

                total_cost = sum(
                    s.cost for t_month, s
                    in {int(s.time_months): s for s in schedule}.items()
                    if t_month <= final.time_months
                )

                detections.append(final.detected)
                if final.detected:
                    stages_at_detection.append(final.tissue.state.value)
                costs.append(total_cost)
                radiation.append(final.cumulative_radiation_mgy)
                if final.alive:
                    alive_at_end += 1

            results[policy_name] = {
                "detection_rate": float(np.mean(detections)),
                "survival_rate": alive_at_end / n_simulations,
                "mean_cost": float(np.mean(costs)),
                "mean_radiation_mgy": float(np.mean(radiation)),
                "stage_distribution": {
                    s: stages_at_detection.count(s) / max(len(stages_at_detection), 1)
                    for s in set(stages_at_detection)
                },
                "n_simulations": n_simulations,
            }

        return results
