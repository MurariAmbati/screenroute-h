# made by murari ambati
"""Value of Information (VoI) analysis.

For each patient, computes which additional test (MRI, genetic testing,
short-interval follow-up) would maximally reduce uncertainty about
the optimal screening route.

This implements Expected Value of Perfect Information (EVPI) and
Expected Value of Sample Information (EVSI) for screening decisions.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable

import numpy as np


@dataclass
class AdditionalTest:
    """A possible additional test/information source."""
    name: str
    cost: float
    information_type: str              # "imaging", "genetic", "clinical"
    description: str


@dataclass
class VoIResult:
    """Value of information analysis result for a single patient."""
    patient_id: str
    evpi: float                        # Expected Value of Perfect Information
    test_evsi: dict[str, float]        # Test name → EVSI
    recommended_test: str | None       # Best test to acquire
    uncertainty_reduction: dict[str, float]
    current_entropy: float
    optimal_action_confidence: float


# Available additional tests for breast screening
ADDITIONAL_TESTS = {
    "breast_mri": AdditionalTest(
        name="Breast MRI",
        cost=1000.0,
        information_type="imaging",
        description="Contrast-enhanced breast MRI for supplemental screening",
    ),
    "genetic_testing": AdditionalTest(
        name="Genetic Panel Testing",
        cost=250.0,
        information_type="genetic",
        description="Multi-gene panel test (BRCA1/2, PALB2, ATM, CHEK2, etc.)",
    ),
    "short_interval_followup": AdditionalTest(
        name="6-Month Follow-Up Mammogram",
        cost=200.0,
        information_type="imaging",
        description="Short-interval diagnostic mammogram in 6 months",
    ),
    "breast_ultrasound": AdditionalTest(
        name="Breast Ultrasound",
        cost=300.0,
        information_type="imaging",
        description="Supplemental whole-breast ultrasound",
    ),
    "tomosynthesis": AdditionalTest(
        name="Digital Breast Tomosynthesis",
        cost=250.0,
        information_type="imaging",
        description="3D mammography for improved lesion detection",
    ),
}


class ValueOfInformationAnalyzer:
    """Compute VoI for screening decisions."""

    def __init__(
        self,
        policy_fn: Callable | None = None,
        world_model_fn: Callable | None = None,
        num_samples: int = 1000,
        seed: int = 42,
    ):
        self.policy_fn = policy_fn
        self.world_model_fn = world_model_fn
        self.num_samples = num_samples
        self.rng = np.random.RandomState(seed)

    def compute_evpi(
        self,
        belief_state: np.ndarray,
        action_values: np.ndarray,
    ) -> float:
        """Compute Expected Value of Perfect Information.

        EVPI = E[max_a V(a|θ)] - max_a E[V(a|θ)]

        If we knew the true cancer state perfectly, how much better
        could we make our screening decision?
        """
        # E[max_a V(a|θ)]: expected value with perfect info
        evpi_perfect = np.mean(np.max(action_values, axis=1))

        # max_a E[V(a|θ)]: best expected value under uncertainty
        best_expected = np.max(np.mean(action_values, axis=0))

        return max(evpi_perfect - best_expected, 0.0)

    def compute_evsi(
        self,
        belief_state: np.ndarray,
        action_values: np.ndarray,
        test_likelihood: np.ndarray,
    ) -> float:
        """Compute Expected Value of Sample Information for a specific test.

        EVSI = E_z[max_a E[V(a|θ)|z]] - max_a E[V(a|θ)]

        How much would a specific test result improve our decision?
        """
        # Posterior update simulation
        n_samples, n_actions = action_values.shape

        # Simulate test outcomes
        test_outcomes = (self.rng.rand(n_samples) < test_likelihood).astype(float)

        # Group by test outcome and find best action
        positive = test_outcomes == 1
        negative = ~positive

        evsi_positive = 0.0
        evsi_negative = 0.0

        if positive.sum() > 0:
            evsi_positive = np.max(np.mean(action_values[positive], axis=0))
        if negative.sum() > 0:
            evsi_negative = np.max(np.mean(action_values[negative], axis=0))

        p_positive = positive.mean()
        evsi_conditional = p_positive * evsi_positive + (1 - p_positive) * evsi_negative
        best_expected = np.max(np.mean(action_values, axis=0))

        return max(evsi_conditional - best_expected, 0.0)

    def analyze_patient(
        self,
        patient_id: str,
        belief_state: np.ndarray,
        action_values: np.ndarray,
    ) -> VoIResult:
        """Full VoI analysis for a patient."""
        evpi = self.compute_evpi(belief_state, action_values)

        # Compute EVSI for each available test
        test_evsi = {}
        uncertainty_reduction = {}

        for test_name, test in ADDITIONAL_TESTS.items():
            # Simulate test likelihood based on belief state
            if test.information_type == "imaging":
                likelihood = np.clip(belief_state[:1].mean() + 0.3, 0, 1)
            elif test.information_type == "genetic":
                likelihood = 0.1  # Base probability of positive genetic test
            else:
                likelihood = 0.5

            evsi = self.compute_evsi(
                belief_state,
                action_values,
                np.full(len(action_values), likelihood),
            )
            test_evsi[test_name] = evsi
            uncertainty_reduction[test_name] = evsi / max(evpi, 1e-10)

        # Recommend test with highest EVSI per cost
        net_values = {
            name: evsi / ADDITIONAL_TESTS[name].cost
            for name, evsi in test_evsi.items()
            if evsi > 0
        }
        recommended = max(net_values, key=net_values.get) if net_values else None

        # Current entropy / confidence
        action_probs = np.exp(action_values.mean(axis=0))
        action_probs = action_probs / action_probs.sum()
        entropy = -np.sum(action_probs * np.log(action_probs + 1e-10))
        confidence = float(action_probs.max())

        return VoIResult(
            patient_id=patient_id,
            evpi=evpi,
            test_evsi=test_evsi,
            recommended_test=recommended,
            uncertainty_reduction=uncertainty_reduction,
            current_entropy=float(entropy),
            optimal_action_confidence=confidence,
        )
