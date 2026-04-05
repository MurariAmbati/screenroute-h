# made by murari ambati
"""
Feature flag system for gradual rollouts and A/B testing.

Supports percentage-based rollouts, user targeting, environment-based flags,
and clinical trial feature gates.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any


class FlagStatus(str, Enum):
    ENABLED = "enabled"
    DISABLED = "disabled"
    PERCENTAGE = "percentage"
    TARGETED = "targeted"


@dataclass
class FeatureFlag:
    name: str
    description: str
    status: FlagStatus = FlagStatus.DISABLED
    percentage: float = 0.0
    target_user_ids: set[str] = field(default_factory=set)
    target_roles: set[str] = field(default_factory=set)
    environments: set[str] = field(default_factory=lambda: {"development", "staging", "production"})
    metadata: dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


# Registry of all feature flags
FLAGS: dict[str, FeatureFlag] = {
    "conformal_prediction_intervals": FeatureFlag(
        name="conformal_prediction_intervals",
        description="Show conformal prediction confidence intervals on risk estimates",
        status=FlagStatus.ENABLED,
    ),
    "mcts_policy_optimization": FeatureFlag(
        name="mcts_policy_optimization",
        description="Use MCTS planner for policy optimization instead of greedy",
        status=FlagStatus.PERCENTAGE,
        percentage=50.0,
    ),
    "llm_clinical_reasoning": FeatureFlag(
        name="llm_clinical_reasoning",
        description="Enable LLM chain-of-thought clinical reasoning in clinician dashboard",
        status=FlagStatus.TARGETED,
        target_roles={"clinician", "admin"},
    ),
    "federated_learning_sim": FeatureFlag(
        name="federated_learning_sim",
        description="Enable federated learning simulation mode",
        status=FlagStatus.DISABLED,
    ),
    "multi_view_fusion": FeatureFlag(
        name="multi_view_fusion",
        description="Enable multi-view mammography fusion for AI analysis",
        status=FlagStatus.ENABLED,
    ),
    "causal_dag_interventions": FeatureFlag(
        name="causal_dag_interventions",
        description="Allow interactive do-calculus interventions on causal DAG",
        status=FlagStatus.ENABLED,
    ),
    "real_time_simulation_streaming": FeatureFlag(
        name="real_time_simulation_streaming",
        description="Stream simulation results via WebSocket in real-time",
        status=FlagStatus.PERCENTAGE,
        percentage=80.0,
    ),
    "genomic_risk_integration": FeatureFlag(
        name="genomic_risk_integration",
        description="Integrate polygenic risk scores into risk ensemble",
        status=FlagStatus.DISABLED,
    ),
    "dicom_ai_overlay": FeatureFlag(
        name="dicom_ai_overlay",
        description="Show AI GradCAM overlay on DICOM viewer",
        status=FlagStatus.ENABLED,
    ),
    "value_of_information_analysis": FeatureFlag(
        name="value_of_information_analysis",
        description="Compute EVPI/EVSI for additional diagnostic tests",
        status=FlagStatus.ENABLED,
    ),
    "equity_audit_dashboard": FeatureFlag(
        name="equity_audit_dashboard",
        description="Show equity/disparity analysis in population explorer",
        status=FlagStatus.ENABLED,
    ),
    "natural_language_reports": FeatureFlag(
        name="natural_language_reports",
        description="Generate natural language clinical reports from structured data",
        status=FlagStatus.TARGETED,
        target_roles={"clinician"},
    ),
    "shared_decision_making_mode": FeatureFlag(
        name="shared_decision_making_mode",
        description="Enable shared decision-making interface for patient-clinician discussions",
        status=FlagStatus.ENABLED,
    ),
    "multi_cancer_screening": FeatureFlag(
        name="multi_cancer_screening",
        description="Extend to multi-cancer screening (lung, cervical, colorectal)",
        status=FlagStatus.DISABLED,
    ),
}


class FeatureFlagService:
    """Evaluate feature flags for users and contexts."""

    def __init__(self, flags: dict[str, FeatureFlag] | None = None):
        self._flags = flags or FLAGS

    def is_enabled(
        self,
        flag_name: str,
        user_id: str | None = None,
        user_role: str | None = None,
        environment: str = "production",
    ) -> bool:
        flag = self._flags.get(flag_name)
        if not flag:
            return False

        if environment not in flag.environments:
            return False

        if flag.status == FlagStatus.ENABLED:
            return True

        if flag.status == FlagStatus.DISABLED:
            return False

        if flag.status == FlagStatus.TARGETED:
            if user_id and user_id in flag.target_user_ids:
                return True
            if user_role and user_role in flag.target_roles:
                return True
            return False

        if flag.status == FlagStatus.PERCENTAGE:
            if not user_id:
                return False
            hash_val = int(
                hashlib.md5(f"{flag_name}:{user_id}".encode()).hexdigest(), 16
            )
            return (hash_val % 10000) < (flag.percentage * 100)

        return False

    def get_all_flags(
        self,
        user_id: str | None = None,
        user_role: str | None = None,
        environment: str = "production",
    ) -> dict[str, bool]:
        return {
            name: self.is_enabled(name, user_id, user_role, environment)
            for name in self._flags
        }

    def override(self, flag_name: str, status: FlagStatus) -> None:
        if flag_name in self._flags:
            self._flags[flag_name].status = status
