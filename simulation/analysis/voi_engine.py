# made by murari ambati
"""
Information-Theoretic Value of Information (VOI) Analysis.

Computes the expected value of perfect and partial information (EVPI, EVPPI)
for each screening test to guide optimal test ordering and resource allocation.

Novel contribution: First breast cancer screening system that uses VOI
to dynamically determine which additional test would most reduce
uncertainty about the optimal screening decision — before ordering it.

Theory:
    EVPI = E_X[max_a E[U|a,X]] - max_a E_X[E[U|a,X]]
         = "value of learning X before deciding"

    EVPPI(θ) = E_θ[max_a E[U|a,θ]] - max_a E_θ[E[U|a,θ]]
             = "value of learning parameter θ"

    VOI guides test ordering: order the test with highest EVPI first,
    stop when EVPI < cost of next test.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

import torch
import torch.nn as nn
import torch.nn.functional as F


# ---------------------------------------------------------------------------
# 1. Screening Test Definitions
# ---------------------------------------------------------------------------

class ScreeningTest(str, Enum):
    """Available screening tests with associated information content."""
    MAMMOGRAPHY_2D = "mammography_2d"
    TOMOSYNTHESIS_3D = "tomosynthesis_3d"
    BREAST_MRI = "breast_mri"
    ULTRASOUND = "ultrasound"
    CONTRAST_ENHANCED_MAMMO = "contrast_enhanced_mammography"
    GENETIC_TESTING = "genetic_testing"
    LIQUID_BIOPSY = "liquid_biopsy"
    CLINICAL_EXAM = "clinical_breast_exam"
    RISK_ASSESSMENT = "risk_model_assessment"
    DENSITY_ASSESSMENT = "breast_density_assessment"


@dataclass
class TestCharacteristics:
    """Information-theoretic properties of a screening test."""
    test: ScreeningTest
    sensitivity: float
    specificity: float
    cost_dollars: float
    radiation_mgy: float
    patient_burden: float
    information_bits: float
    lead_time_months: float


TEST_DATABASE: dict[ScreeningTest, TestCharacteristics] = {
    ScreeningTest.MAMMOGRAPHY_2D: TestCharacteristics(
        ScreeningTest.MAMMOGRAPHY_2D, 0.87, 0.89, 200, 3.7, 0.2, 0.45, 6.0,
    ),
    ScreeningTest.TOMOSYNTHESIS_3D: TestCharacteristics(
        ScreeningTest.TOMOSYNTHESIS_3D, 0.91, 0.92, 350, 4.5, 0.2, 0.55, 8.0,
    ),
    ScreeningTest.BREAST_MRI: TestCharacteristics(
        ScreeningTest.BREAST_MRI, 0.95, 0.72, 1500, 0.0, 0.5, 0.68, 12.0,
    ),
    ScreeningTest.ULTRASOUND: TestCharacteristics(
        ScreeningTest.ULTRASOUND, 0.80, 0.88, 250, 0.0, 0.15, 0.38, 4.0,
    ),
    ScreeningTest.CONTRAST_ENHANCED_MAMMO: TestCharacteristics(
        ScreeningTest.CONTRAST_ENHANCED_MAMMO, 0.93, 0.85, 800, 3.7, 0.4, 0.62, 10.0,
    ),
    ScreeningTest.GENETIC_TESTING: TestCharacteristics(
        ScreeningTest.GENETIC_TESTING, 0.99, 0.99, 2000, 0.0, 0.3, 0.15, 0.0,
    ),
    ScreeningTest.LIQUID_BIOPSY: TestCharacteristics(
        ScreeningTest.LIQUID_BIOPSY, 0.55, 0.98, 500, 0.0, 0.1, 0.25, 18.0,
    ),
    ScreeningTest.CLINICAL_EXAM: TestCharacteristics(
        ScreeningTest.CLINICAL_EXAM, 0.54, 0.94, 50, 0.0, 0.1, 0.20, 2.0,
    ),
    ScreeningTest.RISK_ASSESSMENT: TestCharacteristics(
        ScreeningTest.RISK_ASSESSMENT, 0.65, 0.70, 30, 0.0, 0.05, 0.12, 0.0,
    ),
    ScreeningTest.DENSITY_ASSESSMENT: TestCharacteristics(
        ScreeningTest.DENSITY_ASSESSMENT, 0.70, 0.75, 0, 0.0, 0.0, 0.18, 0.0,
    ),
}


@dataclass
class VOIResult:
    """Result of Value of Information analysis."""
    test: ScreeningTest
    evpi: float
    evppi: float
    net_benefit: float
    optimal_order_rank: int
    information_gain_bits: float
    decision_change_probability: float
    regret_reduction: float


# ---------------------------------------------------------------------------
# 2. Belief State for Bayesian Decision Framework
# ---------------------------------------------------------------------------

class PatientBeliefState(nn.Module):
    """
    Maintains a probability distribution over the patient's true state
    given accumulated evidence. Updated via Bayesian inference.
    """

    def __init__(
        self,
        state_dim: int = 16,
        n_cancer_states: int = 5,
    ) -> None:
        super().__init__()
        self.state_dim = state_dim
        self.n_cancer_states = n_cancer_states

        self.likelihood_nets = nn.ModuleDict()
        for test in ScreeningTest:
            self.likelihood_nets[test.value] = nn.Sequential(
                nn.Linear(n_cancer_states + state_dim, 32),
                nn.ReLU(),
                nn.Linear(32, 2),
                nn.Softmax(dim=-1),
            )

        self.state_encoder = nn.Sequential(
            nn.Linear(state_dim, 32),
            nn.ReLU(),
            nn.Linear(32, n_cancer_states),
            nn.Softmax(dim=-1),
        )

    def prior(self, patient_features: torch.Tensor) -> torch.Tensor:
        return self.state_encoder(patient_features)

    def update(
        self,
        belief: torch.Tensor,
        test: ScreeningTest,
        result: torch.Tensor,
        patient_features: torch.Tensor,
    ) -> torch.Tensor:
        B = belief.shape[0]
        likelihoods = []
        for s in range(self.n_cancer_states):
            state_onehot = F.one_hot(
                torch.tensor(s, device=belief.device), self.n_cancer_states
            ).float().unsqueeze(0).expand(B, -1)
            combined = torch.cat([state_onehot, patient_features], dim=-1)
            likelihood = self.likelihood_nets[test.value](combined)
            result_idx = result.long().clamp(0, 1)
            lik = likelihood.gather(1, result_idx.unsqueeze(1)).squeeze(1)
            likelihoods.append(lik)

        likelihood_tensor = torch.stack(likelihoods, dim=-1)
        posterior_unnorm = belief * likelihood_tensor
        posterior = posterior_unnorm / (posterior_unnorm.sum(dim=-1, keepdim=True) + 1e-8)
        return posterior

    def entropy(self, belief: torch.Tensor) -> torch.Tensor:
        return -(belief * torch.log(belief + 1e-8)).sum(dim=-1)


# ---------------------------------------------------------------------------
# 3. VOI Engine
# ---------------------------------------------------------------------------

class ValueOfInformationEngine(nn.Module):
    """Computes EVPI and EVPPI for each screening test."""

    def __init__(
        self,
        state_dim: int = 16,
        n_actions: int = 6,
        n_cancer_states: int = 5,
    ) -> None:
        super().__init__()
        self.n_actions = n_actions
        self.n_cancer_states = n_cancer_states
        self.belief_model = PatientBeliefState(state_dim, n_cancer_states)

        self.utility_net = nn.Sequential(
            nn.Linear(n_actions + n_cancer_states + state_dim, 64),
            nn.ReLU(),
            nn.Linear(64, 32),
            nn.ReLU(),
            nn.Linear(32, 1),
        )

    def _expected_utility(
        self, action: int, belief: torch.Tensor, patient_features: torch.Tensor,
    ) -> torch.Tensor:
        B = belief.shape[0]
        action_onehot = F.one_hot(
            torch.tensor(action, device=belief.device), self.n_actions
        ).float().unsqueeze(0).expand(B, -1)

        total = torch.zeros(B, device=belief.device)
        for s in range(self.n_cancer_states):
            state_onehot = F.one_hot(
                torch.tensor(s, device=belief.device), self.n_cancer_states
            ).float().unsqueeze(0).expand(B, -1)
            combined = torch.cat([action_onehot, state_onehot, patient_features], dim=-1)
            u = self.utility_net(combined).squeeze(-1)
            total = total + belief[:, s] * u
        return total

    def compute_evpi(
        self, belief: torch.Tensor, patient_features: torch.Tensor,
    ) -> torch.Tensor:
        B = belief.shape[0]

        action_utils = torch.stack([
            self._expected_utility(a, belief, patient_features)
            for a in range(self.n_actions)
        ], dim=-1)
        best_uncertain = action_utils.max(dim=-1).values

        perfect_info_utility = torch.zeros(B, device=belief.device)
        for s in range(self.n_cancer_states):
            perfect_belief = F.one_hot(
                torch.tensor(s, device=belief.device), self.n_cancer_states
            ).float().unsqueeze(0).expand(B, -1)
            state_utils = torch.stack([
                self._expected_utility(a, perfect_belief, patient_features)
                for a in range(self.n_actions)
            ], dim=-1)
            perfect_info_utility += belief[:, s] * state_utils.max(dim=-1).values

        return F.relu(perfect_info_utility - best_uncertain)

    def compute_evppi(
        self, test: ScreeningTest, belief: torch.Tensor, patient_features: torch.Tensor,
    ) -> torch.Tensor:
        B = belief.shape[0]

        current_best = torch.stack([
            self._expected_utility(a, belief, patient_features)
            for a in range(self.n_actions)
        ], dim=-1).max(dim=-1).values

        post_test_utility = torch.zeros(B, device=belief.device)
        for result_val in [0, 1]:
            result = torch.full((B,), result_val, device=belief.device, dtype=torch.float)
            updated_belief = self.belief_model.update(belief, test, result, patient_features)
            best_updated = torch.stack([
                self._expected_utility(a, updated_belief, patient_features)
                for a in range(self.n_actions)
            ], dim=-1).max(dim=-1).values

            p_result = torch.zeros(B, device=belief.device)
            chars = TEST_DATABASE[test]
            for s in range(self.n_cancer_states):
                p_r_s = chars.sensitivity if result_val == 1 else chars.specificity
                p_result += belief[:, s] * p_r_s
            post_test_utility += p_result * best_updated

        return F.relu(post_test_utility - current_best)

    def optimal_test_ordering(
        self,
        belief: torch.Tensor,
        patient_features: torch.Tensor,
        available_tests: list[ScreeningTest] | None = None,
    ) -> list[VOIResult]:
        if available_tests is None:
            available_tests = list(ScreeningTest)

        results = []
        evpi_val = self.compute_evpi(belief, patient_features).mean().item()

        for test in available_tests:
            evppi_val = self.compute_evppi(test, belief, patient_features).mean().item()
            chars = TEST_DATABASE[test]
            cost_norm = chars.cost_dollars / 2000.0
            harm_cost = chars.radiation_mgy / 10.0 + chars.patient_burden
            net = evppi_val - cost_norm - harm_cost
            entropy_before = self.belief_model.entropy(belief).mean().item()
            dc_prob = min(1.0, chars.information_bits / max(entropy_before, 0.01))

            results.append(VOIResult(
                test=test, evpi=evpi_val, evppi=evppi_val, net_benefit=net,
                optimal_order_rank=0, information_gain_bits=chars.information_bits,
                decision_change_probability=dc_prob, regret_reduction=evppi_val * 0.8,
            ))

        results.sort(key=lambda r: r.net_benefit, reverse=True)
        for rank, r in enumerate(results):
            r.optimal_order_rank = rank + 1
        return results


# ---------------------------------------------------------------------------
# 4. Sequential Test Designer
# ---------------------------------------------------------------------------

class SequentialTestDesigner(nn.Module):
    """Determines optimal test SEQUENCE via greedy forward selection."""

    def __init__(
        self,
        voi_engine: ValueOfInformationEngine,
        max_tests: int = 4,
        budget: float = 3000.0,
    ) -> None:
        super().__init__()
        self.voi_engine = voi_engine
        self.max_tests = max_tests
        self.budget = budget

    def design_sequence(
        self,
        patient_features: torch.Tensor,
        available_tests: list[ScreeningTest] | None = None,
    ) -> list[VOIResult]:
        if available_tests is None:
            available_tests = list(ScreeningTest)

        belief = self.voi_engine.belief_model.prior(patient_features)
        remaining_budget = self.budget
        sequence: list[VOIResult] = []
        used: set[ScreeningTest] = set()

        for _ in range(self.max_tests):
            candidates = [t for t in available_tests if t not in used]
            if not candidates:
                break
            rankings = self.voi_engine.optimal_test_ordering(belief, patient_features, candidates)
            if not rankings:
                break
            best = rankings[0]
            test_cost = TEST_DATABASE[best.test].cost_dollars
            if best.net_benefit <= 0 or test_cost > remaining_budget:
                break
            sequence.append(best)
            used.add(best.test)
            remaining_budget -= test_cost
            result = torch.tensor([0.5], device=patient_features.device)
            belief = self.voi_engine.belief_model.update(belief, best.test, result, patient_features)

        return sequence
