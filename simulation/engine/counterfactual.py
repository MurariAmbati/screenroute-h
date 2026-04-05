# made by murari ambati
"""
Counterfactual simulation engine.

Answers "what if" questions about screening policies:
- What if this patient had started screening at 40 instead of 50?
- What if MRI supplementation had been used for dense breasts?
- What if a racial equity constraint had been applied?
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import numpy as np


@dataclass
class CounterfactualScenario:
    scenario_id: str
    name: str
    description: str
    interventions: dict[str, Any]
    patient_id: str | None = None
    population_filter: dict[str, Any] | None = None


@dataclass
class FactualOutcome:
    policy_name: str
    screening_events: list[dict]
    cancer_detected: bool = False
    detection_age: float | None = None
    stage_at_detection: str | None = None
    total_screenings: int = 0
    false_positives: int = 0
    overdiagnosed: bool = False
    total_radiation_msv: float = 0.0
    qalys: float = 0.0


@dataclass
class CounterfactualResult:
    scenario: CounterfactualScenario
    factual: FactualOutcome
    counterfactual: FactualOutcome
    individual_treatment_effect: float = 0.0
    number_needed_to_screen: float | None = None
    net_benefit: float = 0.0
    confidence_interval: tuple[float, float] = (0.0, 0.0)


class CounterfactualSimulator:
    """
    Run counterfactual "what-if" simulations for screening policy analysis.
    
    Uses the structural causal model from the causal DAG to simulate
    interventions and estimate individual treatment effects.
    """

    def __init__(self, seed: int = 42):
        self.rng = np.random.RandomState(seed)

    def simulate_individual(
        self,
        patient: dict,
        factual_policy: dict,
        counterfactual_policy: dict,
        horizon_years: int = 20,
    ) -> CounterfactualResult:
        """Simulate factual vs counterfactual outcomes for one patient."""
        factual = self._simulate_trajectory(patient, factual_policy, horizon_years)
        counterfactual = self._simulate_trajectory(patient, counterfactual_policy, horizon_years)

        ite = counterfactual.qalys - factual.qalys

        scenario = CounterfactualScenario(
            scenario_id=f"cf_{patient.get('id', 'unknown')}",
            name="Individual counterfactual",
            description=f"Comparing {factual_policy.get('name', 'A')} vs {counterfactual_policy.get('name', 'B')}",
            interventions=counterfactual_policy,
            patient_id=patient.get("id"),
        )

        return CounterfactualResult(
            scenario=scenario,
            factual=factual,
            counterfactual=counterfactual,
            individual_treatment_effect=ite,
            net_benefit=ite,
        )

    def simulate_population(
        self,
        patients: list[dict],
        factual_policy: dict,
        counterfactual_policy: dict,
        horizon_years: int = 20,
    ) -> dict:
        """Simulate factual vs counterfactual for a population."""
        results = []
        for patient in patients:
            result = self.simulate_individual(
                patient, factual_policy, counterfactual_policy, horizon_years
            )
            results.append(result)

        ites = [r.individual_treatment_effect for r in results]
        ate = np.mean(ites) if ites else 0.0
        ate_ci = (
            float(np.percentile(ites, 2.5)) if ites else 0.0,
            float(np.percentile(ites, 97.5)) if ites else 0.0,
        )

        factual_cancers = sum(1 for r in results if r.factual.cancer_detected)
        cf_cancers = sum(1 for r in results if r.counterfactual.cancer_detected)
        factual_fps = sum(r.factual.false_positives for r in results)
        cf_fps = sum(r.counterfactual.false_positives for r in results)

        return {
            "n_patients": len(patients),
            "average_treatment_effect": float(ate),
            "ate_95_ci": ate_ci,
            "factual_cancers_detected": factual_cancers,
            "counterfactual_cancers_detected": cf_cancers,
            "additional_cancers_detected": cf_cancers - factual_cancers,
            "factual_false_positives": factual_fps,
            "counterfactual_false_positives": cf_fps,
            "nns": len(patients) / max(cf_cancers - factual_cancers, 1),
        }

    def _simulate_trajectory(
        self,
        patient: dict,
        policy: dict,
        horizon_years: int,
    ) -> FactualOutcome:
        """Simulate a single screening trajectory under a given policy."""
        age = patient.get("age", 40)
        baseline_risk = patient.get("annual_risk", 0.002)
        density = patient.get("density", "b")
        start_age = policy.get("start_age", 40)
        interval = policy.get("interval_months", 24) / 12
        modality = policy.get("modality", "mammography")

        events = []
        cancer_detected = False
        detection_age = None
        stage = None
        fp_count = 0
        total_radiation = 0.0
        qalys = 0.0
        cumulative_risk = 0.0

        preclinical_age = None
        # Determine if/when cancer develops
        for y in range(horizon_years):
            risk_this_year = baseline_risk * (1 + 0.02 * y)
            if density in ("c", "d"):
                risk_this_year *= 1.5

            if self.rng.random() < risk_this_year and preclinical_age is None:
                preclinical_age = age + y

        for y in range(horizon_years):
            current_age = age + y
            qalys += 1.0  # baseline QALY per year

            # Screening event
            if current_age >= start_age and (current_age - start_age) % interval < 1:
                events.append({"age": current_age, "type": "screening", "modality": modality})
                total_radiation += 0.4 if modality == "mammography" else 0.0

                # Detection
                if preclinical_age and current_age >= preclinical_age and not cancer_detected:
                    sensitivity = 0.87 if density in ("a", "b") else 0.70
                    if "mri" in modality:
                        sensitivity = 0.95
                    if self.rng.random() < sensitivity:
                        cancer_detected = True
                        detection_age = current_age
                        years_since_onset = current_age - preclinical_age
                        if years_since_onset < 2:
                            stage = "I"
                            qalys -= 0.2
                        elif years_since_onset < 5:
                            stage = "II"
                            qalys -= 0.5
                        else:
                            stage = "III"
                            qalys -= 1.5
                        break
                else:
                    if self.rng.random() < 0.10:
                        fp_count += 1
                        qalys -= 0.05

        return FactualOutcome(
            policy_name=policy.get("name", "unnamed"),
            screening_events=events,
            cancer_detected=cancer_detected,
            detection_age=detection_age,
            stage_at_detection=stage,
            total_screenings=len(events),
            false_positives=fp_count,
            total_radiation_msv=total_radiation,
            qalys=qalys,
        )


def standard_scenarios() -> list[CounterfactualScenario]:
    """Pre-defined counterfactual scenarios for analysis."""
    return [
        CounterfactualScenario(
            scenario_id="early_start",
            name="Early Start (Age 40 vs 50)",
            description="Impact of starting annual screening at 40 instead of 50",
            interventions={"start_age": 40, "interval_months": 12},
        ),
        CounterfactualScenario(
            scenario_id="mri_supplement",
            name="MRI Supplementation for Dense Breasts",
            description="Adding annual MRI for women with heterogeneously/extremely dense breasts",
            interventions={"modality": "mammography+mri", "density_threshold": "c"},
        ),
        CounterfactualScenario(
            scenario_id="risk_adaptive",
            name="Risk-Adaptive Intervals",
            description="Personalized intervals based on individual risk level",
            interventions={"interval_mode": "risk_adaptive"},
        ),
        CounterfactualScenario(
            scenario_id="equity_adjusted",
            name="Equity-Adjusted Policy",
            description="Policy with racial equity constraints on screening access",
            interventions={"equity_constraint": True, "max_disparity": 0.05},
        ),
    ]
