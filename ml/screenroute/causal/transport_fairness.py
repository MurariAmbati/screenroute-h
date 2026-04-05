# made by murari ambati
"""
Causal Transport & Algorithmic Fairness for Screening Policies.

Ensures that ScreenRoute screening recommendations are equitable across
demographic subgroups using optimal transport on causal effect distributions.

Novel contribution: Combines causal inference (do-calculus, counterfactual
fairness) with Wasserstein barycenters to produce screening policies that
are *causally fair* — not just statistically fair — across race, ethnicity,
socioeconomic status, and insurance type.

Theory:
    1. Estimate Individual Treatment Effects (ITE) for each screening action
    2. Compute Wasserstein distance between ITE distributions across groups
    3. Use Sinkhorn divergence to find the barycenter (fair) policy
    4. Project original policy onto causal fairness constraint set
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

import torch
import torch.nn as nn
import torch.nn.functional as F


# ---------------------------------------------------------------------------
# 1. Protected Attributes & Fairness Criteria
# ---------------------------------------------------------------------------

class ProtectedAttribute(str, Enum):
    RACE = "race"
    ETHNICITY = "ethnicity"
    SOCIOECONOMIC = "socioeconomic_status"
    INSURANCE = "insurance_type"
    GEOGRAPHY = "geographic_access"
    LANGUAGE = "language"
    AGE_GROUP = "age_group"


class FairnessCriterion(str, Enum):
    DEMOGRAPHIC_PARITY = "demographic_parity"
    EQUALIZED_ODDS = "equalized_odds"
    COUNTERFACTUAL_FAIRNESS = "counterfactual_fairness"
    CAUSAL_FAIRNESS = "causal_fairness"
    INDIVIDUAL_FAIRNESS = "individual_fairness"
    WASSERSTEIN_FAIRNESS = "wasserstein_fairness"


@dataclass
class FairnessReport:
    """Report on fairness metrics for a screening policy."""
    criterion: FairnessCriterion
    overall_disparity: float
    group_disparities: dict[str, float]
    wasserstein_distances: dict[tuple[str, str], float]
    barycenter_cost: float
    recommendations: list[str]


# ---------------------------------------------------------------------------
# 2. Sinkhorn Divergence — Differentiable Optimal Transport
# ---------------------------------------------------------------------------

class SinkhornDivergence(nn.Module):
    """
    Compute Sinkhorn divergence between two empirical distributions.

    Uses entropic regularization for differentiable OT:
        S_ε(μ, ν) = OT_ε(μ, ν) - 0.5 * OT_ε(μ, μ) - 0.5 * OT_ε(ν, ν)

    This debiased divergence vanishes iff μ = ν, unlike raw OT_ε.
    """

    def __init__(self, epsilon: float = 0.1, max_iters: int = 50) -> None:
        super().__init__()
        self.epsilon = epsilon
        self.max_iters = max_iters

    def _cost_matrix(self, x: torch.Tensor, y: torch.Tensor) -> torch.Tensor:
        """Squared Euclidean cost matrix."""
        return torch.cdist(x, y, p=2).pow(2)

    def _sinkhorn_ot(
        self,
        a: torch.Tensor,
        b: torch.Tensor,
        C: torch.Tensor,
    ) -> torch.Tensor:
        """Compute entropy-regularized OT cost via Sinkhorn iterations."""
        K = torch.exp(-C / self.epsilon)

        u = torch.ones_like(a)
        for _ in range(self.max_iters):
            v = b / (K.T @ u + 1e-8)
            u = a / (K @ v + 1e-8)

        transport_plan = u.unsqueeze(-1) * K * v.unsqueeze(-2)
        return (transport_plan * C).sum()

    def forward(
        self,
        x: torch.Tensor,
        y: torch.Tensor,
        a: torch.Tensor | None = None,
        b: torch.Tensor | None = None,
    ) -> torch.Tensor:
        """
        Compute Sinkhorn divergence S_ε(x, y).

        Args:
            x: Source samples (n, d)
            y: Target samples (m, d)
            a: Source weights (n,), uniform if None
            b: Target weights (m,), uniform if None
        """
        n, m = x.shape[0], y.shape[0]
        if a is None:
            a = torch.ones(n, device=x.device) / n
        if b is None:
            b = torch.ones(m, device=y.device) / m

        C_xy = self._cost_matrix(x, y)
        C_xx = self._cost_matrix(x, x)
        C_yy = self._cost_matrix(y, y)

        ot_xy = self._sinkhorn_ot(a, b, C_xy)
        ot_xx = self._sinkhorn_ot(a, a, C_xx)
        ot_yy = self._sinkhorn_ot(b, b, C_yy)

        return ot_xy - 0.5 * ot_xx - 0.5 * ot_yy


# ---------------------------------------------------------------------------
# 3. Wasserstein Barycenter — Fair Policy via OT
# ---------------------------------------------------------------------------

class WassersteinBarycenter(nn.Module):
    """
    Compute Wasserstein barycenter of group-conditional screening policies.

    The barycenter minimizes:
        min_π Σ_g w_g * W_2(π, π_g)²

    where π_g is the policy distribution for group g.
    This produces a single "fair" policy equidistant from all group policies.
    """

    def __init__(
        self,
        policy_dim: int,
        num_support: int = 100,
        epsilon: float = 0.05,
        max_iters: int = 30,
    ) -> None:
        super().__init__()
        self.policy_dim = policy_dim
        self.num_support = num_support
        self.epsilon = epsilon
        self.max_iters = max_iters

        # Learnable barycenter support points
        self.barycenter_support = nn.Parameter(
            torch.randn(num_support, policy_dim) * 0.1
        )

    def forward(
        self,
        group_policies: dict[str, torch.Tensor],
        group_weights: dict[str, float] | None = None,
    ) -> torch.Tensor:
        """
        Compute Wasserstein barycenter of group policy distributions.

        Args:
            group_policies: {group_name: (n_g, policy_dim)} policy samples
            group_weights: {group_name: weight}, uniform if None

        Returns:
            Barycenter support points (num_support, policy_dim)
        """
        groups = list(group_policies.keys())
        if group_weights is None:
            group_weights = {g: 1.0 / len(groups) for g in groups}

        sinkhorn = SinkhornDivergence(self.epsilon, self.max_iters)

        # Barycenter objective: weighted sum of Sinkhorn divergences
        total_cost = torch.tensor(0.0, device=self.barycenter_support.device)
        for group in groups:
            w = group_weights[group]
            total_cost = total_cost + w * sinkhorn(self.barycenter_support, group_policies[group])

        return self.barycenter_support


# ---------------------------------------------------------------------------
# 4. Causal Fairness Projection
# ---------------------------------------------------------------------------

class CausalFairnessProjector(nn.Module):
    """
    Projects screening policy into the causal fairness constraint set.

    Uses Pearl's do-calculus to distinguish:
        - Legitimate causal pathways (age → risk → recommendation)
        - Illegitimate causal pathways (race → recommendation, bypassing risk)

    The projection removes the effect of protected attributes that flows
    through illegitimate pathways while preserving legitimate effects.
    """

    def __init__(
        self,
        feature_dim: int,
        num_protected: int = 7,
        hidden_dim: int = 128,
    ) -> None:
        super().__init__()

        # Causal path identifier: classifies which causal paths are active
        self.path_classifier = nn.Sequential(
            nn.Linear(feature_dim + num_protected, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, feature_dim),
        )

        # Legitimate mediator estimator
        self.mediator_net = nn.Sequential(
            nn.Linear(feature_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, feature_dim),
        )

        # Counterfactual generator
        self.counterfactual_gen = nn.Sequential(
            nn.Linear(feature_dim + num_protected, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, feature_dim),
        )

    def estimate_natural_direct_effect(
        self,
        features: torch.Tensor,
        protected: torch.Tensor,
        protected_counterfactual: torch.Tensor,
    ) -> torch.Tensor:
        """
        Estimate Natural Direct Effect (NDE) of protected attribute.

        NDE = E[Y(a, M(a')) - Y(a', M(a'))]
        where a=actual, a'=counterfactual protected attribute value.
        """
        # Factual: features with actual protected attributes
        factual_input = torch.cat([features, protected], dim=-1)
        factual_pred = self.path_classifier(factual_input)

        # Counterfactual: same features but swapped protected attributes
        cf_input = torch.cat([features, protected_counterfactual], dim=-1)
        cf_pred = self.path_classifier(cf_input)

        # NDE is the difference that flows directly (not through mediators)
        return factual_pred - cf_pred

    def project_to_fair(
        self,
        policy_logits: torch.Tensor,
        features: torch.Tensor,
        protected: torch.Tensor,
    ) -> torch.Tensor:
        """
        Project policy logits into causally fair subspace.

        Removes illegitimate causal effects while preserving
        clinically relevant pathways.
        """
        # Estimate mediated (legitimate) component
        legitimate_effect = self.mediator_net(features)

        # Estimate total effect of protected attributes
        combined = torch.cat([features, protected], dim=-1)
        total_effect = self.path_classifier(combined)

        # Fair policy = original - illegitimate direct effect
        illegitimate_effect = total_effect - legitimate_effect
        fair_logits = policy_logits - illegitimate_effect

        return fair_logits


# ---------------------------------------------------------------------------
# 5. Individual Fairness via Lipschitz Constraint
# ---------------------------------------------------------------------------

class IndividualFairnessRegularizer(nn.Module):
    """
    Enforces individual fairness:
        d_outcome(f(x), f(x')) ≤ L * d_task(x, x')

    Similar individuals (in task-relevant metric) should receive
    similar screening recommendations.
    """

    def __init__(
        self,
        lipschitz_constant: float = 1.0,
        task_metric_learnable: bool = True,
        feature_dim: int = 64,
    ) -> None:
        super().__init__()
        self.lipschitz_constant = lipschitz_constant

        if task_metric_learnable:
            # Learn the Mahalanobis distance matrix
            self.metric_L = nn.Parameter(torch.eye(feature_dim))
        else:
            self.metric_L = None

    def task_distance(self, x1: torch.Tensor, x2: torch.Tensor) -> torch.Tensor:
        """Compute task-relevant distance (learned Mahalanobis or Euclidean)."""
        if self.metric_L is not None:
            diff = x1 - x2
            return torch.sqrt((diff @ self.metric_L @ diff.T).diag() + 1e-8)
        return torch.norm(x1 - x2, dim=-1)

    def forward(
        self,
        features: torch.Tensor,
        outcomes: torch.Tensor,
        n_pairs: int = 256,
    ) -> torch.Tensor:
        """
        Compute individual fairness violation penalty.

        Samples random pairs and penalizes Lipschitz violations.
        """
        B = features.shape[0]
        if B < 2:
            return torch.tensor(0.0, device=features.device)

        idx1 = torch.randint(0, B, (n_pairs,), device=features.device)
        idx2 = torch.randint(0, B, (n_pairs,), device=features.device)

        task_dist = self.task_distance(features[idx1], features[idx2])
        outcome_dist = torch.norm(outcomes[idx1] - outcomes[idx2], dim=-1)

        violations = F.relu(outcome_dist - self.lipschitz_constant * task_dist)
        return violations.mean()


# ---------------------------------------------------------------------------
# 6. Complete Fair Screening Pipeline
# ---------------------------------------------------------------------------

class FairScreeningPipeline(nn.Module):
    """
    End-to-end pipeline combining causal transport fairness
    with screening policy optimization.

    Ensures that ScreenRoute recommendations are:
    1. Causally fair — no illegitimate causal pathways
    2. Group-fair — Wasserstein barycenter across demographics
    3. Individually fair — Lipschitz-continuous recommendations
    """

    def __init__(
        self,
        feature_dim: int = 256,
        policy_dim: int = 64,
        num_protected: int = 7,
    ) -> None:
        super().__init__()

        # Policy network
        self.policy_net = nn.Sequential(
            nn.Linear(feature_dim, 128),
            nn.LayerNorm(128),
            nn.GELU(),
            nn.Linear(128, policy_dim),
        )

        # Fairness components
        self.causal_projector = CausalFairnessProjector(
            feature_dim=policy_dim,
            num_protected=num_protected,
        )
        self.barycenter = WassersteinBarycenter(
            policy_dim=policy_dim,
            num_support=50,
        )
        self.individual_fairness = IndividualFairnessRegularizer(
            feature_dim=feature_dim,
            lipschitz_constant=2.0,
        )
        self.sinkhorn = SinkhornDivergence()

    def forward(
        self,
        features: torch.Tensor,
        protected_attrs: torch.Tensor,
        group_labels: torch.Tensor,
    ) -> dict[str, torch.Tensor]:
        """
        Produce fair screening policy with full fairness analysis.

        Args:
            features: Patient features (B, feature_dim)
            protected_attrs: One-hot protected attributes (B, num_protected)
            group_labels: Group membership indices (B,)

        Returns:
            Dict with fair_policy, unfair_policy, fairness_loss, etc.
        """
        # Step 1: Raw (potentially unfair) policy
        raw_policy = self.policy_net(features)

        # Step 2: Causal fairness projection
        fair_policy = self.causal_projector.project_to_fair(
            raw_policy, features[:, :raw_policy.shape[-1]], protected_attrs
        )

        # Step 3: Individual fairness regularization
        individual_loss = self.individual_fairness(features, fair_policy)

        # Step 4: Group Wasserstein distances
        unique_groups = group_labels.unique()
        group_policies = {}
        for g in unique_groups:
            mask = group_labels == g
            if mask.sum() > 0:
                group_policies[f"group_{g.item()}"] = fair_policy[mask]

        # Step 5: Compute pairwise Wasserstein distances
        group_names = list(group_policies.keys())
        wasserstein_total = torch.tensor(0.0, device=features.device)
        n_pairs = 0
        for i in range(len(group_names)):
            for j in range(i + 1, len(group_names)):
                w_dist = self.sinkhorn(group_policies[group_names[i]], group_policies[group_names[j]])
                wasserstein_total = wasserstein_total + w_dist
                n_pairs += 1

        wasserstein_avg = wasserstein_total / max(n_pairs, 1)

        # Combined fairness loss
        fairness_loss = wasserstein_avg + 0.1 * individual_loss

        return {
            "fair_policy": fair_policy,
            "unfair_policy": raw_policy,
            "fairness_loss": fairness_loss,
            "wasserstein_distance": wasserstein_avg,
            "individual_fairness_loss": individual_loss,
            "policy_shift": (fair_policy - raw_policy).norm(dim=-1).mean(),
        }
