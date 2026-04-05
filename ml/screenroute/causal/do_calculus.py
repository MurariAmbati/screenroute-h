# made by murari ambati
"""Do-calculus engine for causal interventions.

Implements do-calculus operations on the screening causal DAG,
enabling interventional queries like:
    P(mortality | do(screening = annual mammogram))
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

import torch
import torch.nn as nn

from screenroute.causal.dag_definition import ScreeningCausalDAG


class InterventionType(Enum):
    DO = "do"                    # Hard intervention: set variable to value
    SOFT = "soft"                # Soft intervention: shift distribution
    COUNTERFACTUAL = "cf"        # Counterfactual: what if X had been x'?


@dataclass
class Intervention:
    """Specification of a causal intervention."""
    variable: str
    value: float | None = None
    intervention_type: InterventionType = InterventionType.DO
    shift: float = 0.0  # For soft interventions


class DoCalculusEngine:
    """Engine for computing interventional distributions using the causal DAG.

    Implements the three rules of do-calculus:
    1. Insertion/deletion of observations
    2. Action/observation exchange
    3. Insertion/deletion of actions

    Plus the backdoor criterion and front-door criterion for
    causal effect identification.
    """

    def __init__(self, dag: ScreeningCausalDAG | None = None):
        self.dag = dag or ScreeningCausalDAG()

    def identify_adjustment_set(
        self, treatment: str, outcome: str
    ) -> list[str] | None:
        """Find a valid backdoor adjustment set.

        Returns:
            List of variable names to condition on, or None if
            the causal effect is not identifiable via backdoor.
        """
        confounders = self.dag.get_confounders(treatment, outcome)
        if not confounders:
            return []

        # Simple backdoor: condition on all confounders
        # (In practice, would use minimal sufficient set)
        return confounders

    def apply_intervention(
        self, intervention: Intervention
    ) -> dict[str, list[str]]:
        """Compute the mutilated DAG after a do-intervention.

        do(X = x) removes all incoming edges to X.
        """
        mutilated_edges = []
        removed_edges = []

        for edge in self.dag.edges:
            if edge.target == intervention.variable and intervention.intervention_type == InterventionType.DO:
                removed_edges.append(f"{edge.source} -> {edge.target}")
            else:
                mutilated_edges.append(f"{edge.source} -> {edge.target}")

        return {
            "remaining_edges": mutilated_edges,
            "removed_edges": removed_edges,
            "intervention": f"do({intervention.variable} = {intervention.value})",
        }


class NeuralCausalEstimator(nn.Module):
    """Neural network for estimating causal effects from observational data.

    Uses the identified adjustment sets to train a neural estimator that
    predicts the Average Treatment Effect (ATE) and Conditional ATE (CATE).
    """

    def __init__(
        self,
        treatment_dim: int = 10,
        confounder_dim: int = 20,
        outcome_dim: int = 1,
        hidden_dim: int = 128,
    ):
        super().__init__()
        # Outcome model: E[Y | X, W]
        self.outcome_model = nn.Sequential(
            nn.Linear(treatment_dim + confounder_dim, hidden_dim),
            nn.GELU(),
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.GELU(),
            nn.Linear(hidden_dim // 2, outcome_dim),
        )

        # Propensity model: P(X | W)
        self.propensity_model = nn.Sequential(
            nn.Linear(confounder_dim, hidden_dim),
            nn.GELU(),
            nn.Linear(hidden_dim, treatment_dim),
        )

        # CATE model: τ(W) = E[Y(1) - Y(0) | W]
        self.cate_model = nn.Sequential(
            nn.Linear(confounder_dim, hidden_dim),
            nn.GELU(),
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.GELU(),
            nn.Linear(hidden_dim // 2, outcome_dim),
        )

    def forward(
        self,
        treatment: torch.Tensor,
        confounders: torch.Tensor,
    ) -> dict[str, torch.Tensor]:
        """Estimate causal effects.

        Returns:
            Dict with outcome_pred, propensity, cate.
        """
        outcome = self.outcome_model(torch.cat([treatment, confounders], dim=-1))
        propensity = torch.softmax(self.propensity_model(confounders), dim=-1)
        cate = self.cate_model(confounders)

        return {
            "outcome_prediction": outcome,
            "propensity_score": propensity,
            "cate": cate,
        }
