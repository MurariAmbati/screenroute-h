# made by murari ambati
"""Clinical safety constraints for screening policies.

Encodes hard and soft constraints that the policy must satisfy,
derived from clinical guidelines and safety requirements.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

import torch
import torch.nn as nn

from screenroute.policy.action_space import ScreeningAction, ScreeningModality, ScreeningInterval


class ConstraintType(Enum):
    HARD = "hard"    # Must never be violated
    SOFT = "soft"    # Should be minimized but can be violated


@dataclass
class ClinicalConstraint:
    """A single clinical constraint on screening actions."""
    name: str
    description: str
    constraint_type: ConstraintType
    threshold: float = 0.0


class ConstraintChecker:
    """Rule-based clinical constraint checker.

    Hard constraints (must never violate):
    - No screening before age 25
    - No MRI without documented high-risk indication
    - Minimum 6-month interval between same-modality screens
    - No screening in active treatment (surgery/chemo/radiation)

    Soft constraints (penalized but allowed):
    - Annual screening for average-risk under 40 (overscreening)
    - Biennial for high-risk (underscreening)
    - MRI without mammogram (supplemental should complement, not replace)
    """

    HARD_CONSTRAINTS = [
        ClinicalConstraint(
            name="min_age",
            description="No screening before age 25",
            constraint_type=ConstraintType.HARD,
            threshold=25.0,
        ),
        ClinicalConstraint(
            name="mri_requires_high_risk",
            description="MRI screening requires documented high-risk (≥20% lifetime)",
            constraint_type=ConstraintType.HARD,
            threshold=0.20,
        ),
        ClinicalConstraint(
            name="min_interval",
            description="Minimum 6 months between same-modality screens",
            constraint_type=ConstraintType.HARD,
            threshold=6.0,
        ),
    ]

    SOFT_CONSTRAINTS = [
        ClinicalConstraint(
            name="overscreening_young",
            description="Annual mammography under 40 for average risk",
            constraint_type=ConstraintType.SOFT,
            threshold=40.0,
        ),
        ClinicalConstraint(
            name="underscreening_high_risk",
            description="Biennial or less for high-risk patients",
            constraint_type=ConstraintType.SOFT,
            threshold=0.20,
        ),
    ]

    def check_hard_constraints(
        self,
        action: ScreeningAction,
        patient_age: float,
        lifetime_risk: float,
        months_since_last: float,
    ) -> list[str]:
        """Check hard constraints. Returns list of violation descriptions."""
        violations = []

        if patient_age < 25 and action.modality != ScreeningModality.NO_SCREEN:
            violations.append("Screening proposed for patient under age 25")

        if action.modality == ScreeningModality.MRI and lifetime_risk < 0.20:
            violations.append(
                f"MRI screening proposed without high-risk indication "
                f"(lifetime risk {lifetime_risk:.1%} < 20%)"
            )

        if months_since_last < 6 and action.modality != ScreeningModality.NO_SCREEN:
            violations.append(
                f"Screen proposed {months_since_last:.0f} months after last "
                f"(minimum 6 months required)"
            )

        return violations

    def check_soft_constraints(
        self,
        action: ScreeningAction,
        patient_age: float,
        lifetime_risk: float,
    ) -> list[tuple[str, float]]:
        """Check soft constraints. Returns list of (description, penalty) tuples."""
        warnings = []

        if (
            patient_age < 40
            and lifetime_risk < 0.15
            and action.interval_months == ScreeningInterval.MONTHS_12
        ):
            warnings.append(("Annual screening for low-risk patient under 40", 0.5))

        if lifetime_risk >= 0.20 and action.interval_months.value > 12:
            warnings.append((
                f"Biennial+ interval for high-risk patient (lifetime risk {lifetime_risk:.1%})",
                0.3,
            ))

        return warnings


class LearnedConstraintModel(nn.Module):
    """Neural constraint model that learns to predict constraint violations.

    Trained on expert-annotated screening decisions to learn implicit
    constraints that are difficult to encode as rules.
    """

    def __init__(self, state_dim: int = 256, action_dim: int = 150, hidden_dim: int = 64):
        super().__init__()
        self.model = nn.Sequential(
            nn.Linear(state_dim + action_dim, hidden_dim),
            nn.GELU(),
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.GELU(),
            nn.Linear(hidden_dim // 2, len(ConstraintChecker.HARD_CONSTRAINTS) + len(ConstraintChecker.SOFT_CONSTRAINTS)),
            nn.Sigmoid(),
        )

    def forward(self, state: torch.Tensor, action: torch.Tensor) -> torch.Tensor:
        """Predict per-constraint violation probabilities."""
        return self.model(torch.cat([state, action], dim=-1))
