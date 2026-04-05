# made by murari ambati
"""Baseline screening policies for comparison."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np


@dataclass
class PolicyDefinition:
    """A named screening policy with action selection logic."""
    name: str
    description: str


class BaselinePolicy:
    """Base class for deterministic baseline screening policies."""

    def __init__(self, name: str):
        self.name = name

    def select_action(self, state: dict[str, Any]) -> int:
        """Select screening action given patient state.

        Returns action index (0 = no screening, 1+ = screening modality/interval).
        """
        raise NotImplementedError


class USPSTFPolicy(BaselinePolicy):
    """USPSTF: Biennial mammography age 40-74."""

    def __init__(self):
        super().__init__("USPSTF")

    def select_action(self, state: dict[str, Any]) -> int:
        age = state.get("age", 0)
        months_since_screen = state.get("months_since_last_screen", 999)
        if 40 <= age <= 74 and months_since_screen >= 24:
            return 1  # Mammography
        return 0


class ACSPolicy(BaselinePolicy):
    """ACS: Annual 45-54, biennial 55+, option 40-44."""

    def __init__(self):
        super().__init__("ACS")

    def select_action(self, state: dict[str, Any]) -> int:
        age = state.get("age", 0)
        months_since = state.get("months_since_last_screen", 999)
        if 45 <= age <= 54 and months_since >= 12:
            return 1
        if age >= 55 and months_since >= 24:
            return 1
        if 40 <= age <= 44 and months_since >= 12:
            return 1  # Option to screen
        return 0


class ACRPolicy(BaselinePolicy):
    """ACR: Annual mammography from age 40, MRI for high-risk."""

    def __init__(self):
        super().__init__("ACR")

    def select_action(self, state: dict[str, Any]) -> int:
        age = state.get("age", 0)
        months_since = state.get("months_since_last_screen", 999)
        lifetime_risk = state.get("lifetime_risk", 0.12)

        if age >= 40 and months_since >= 12:
            if lifetime_risk >= 0.20:
                return 2  # MRI + mammography
            return 1
        return 0


class NCCNPolicy(BaselinePolicy):
    """NCCN: Risk-stratified screening."""

    def __init__(self):
        super().__init__("NCCN")

    def select_action(self, state: dict[str, Any]) -> int:
        age = state.get("age", 0)
        months_since = state.get("months_since_last_screen", 999)
        lifetime_risk = state.get("lifetime_risk", 0.12)
        brca = state.get("brca_carrier", False)

        if brca and age >= 25 and months_since >= 6:
            return 2  # Alternating MRI/mammography every 6 months
        if lifetime_risk >= 0.20 and age >= 25 and months_since >= 12:
            return 2
        if age >= 40 and months_since >= 12:
            return 1
        return 0


class NoScreeningPolicy(BaselinePolicy):
    """No screening baseline (for comparison)."""

    def __init__(self):
        super().__init__("NoScreening")

    def select_action(self, state: dict[str, Any]) -> int:
        return 0


ALL_BASELINE_POLICIES = {
    "uspstf": USPSTFPolicy(),
    "acs": ACSPolicy(),
    "acr": ACRPolicy(),
    "nccn": NCCNPolicy(),
    "no_screening": NoScreeningPolicy(),
}
