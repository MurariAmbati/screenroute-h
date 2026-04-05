# made by murari ambati
"""Screening action space definition.

Defines the discrete action space for breast cancer screening decisions,
including modality selection, timing, and supplemental screening options.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import IntEnum


class ScreeningModality(IntEnum):
    """Available screening modalities."""
    NO_SCREEN = 0
    MAMMOGRAM_2D = 1
    MAMMOGRAM_3D_TOMO = 2
    MRI = 3
    ULTRASOUND = 4
    CONTRAST_ENHANCED_MAMMO = 5


class ScreeningInterval(IntEnum):
    """Screening interval options (months)."""
    MONTHS_6 = 6
    MONTHS_12 = 12
    MONTHS_18 = 18
    MONTHS_24 = 24
    MONTHS_36 = 36


class SupplementalAction(IntEnum):
    """Supplemental screening/diagnostic actions."""
    NONE = 0
    GENETIC_TESTING = 1
    SHORT_INTERVAL_FOLLOWUP = 2
    BIOPSY_RECOMMEND = 3
    RISK_REDUCING_MEDICATION = 4


@dataclass
class ScreeningAction:
    """A complete screening action combining modality, interval, and supplemental."""
    modality: ScreeningModality
    interval_months: ScreeningInterval
    supplemental: SupplementalAction = SupplementalAction.NONE

    @property
    def action_index(self) -> int:
        """Flatten to a single integer index for the policy network."""
        return (
            self.modality.value * len(ScreeningInterval) * len(SupplementalAction)
            + (list(ScreeningInterval).index(self.interval_months)) * len(SupplementalAction)
            + self.supplemental.value
        )

    @classmethod
    def from_index(cls, index: int) -> ScreeningAction:
        """Reconstruct action from a flat index."""
        intervals = list(ScreeningInterval)
        n_supplemental = len(SupplementalAction)
        n_interval = len(intervals)

        modality_idx = index // (n_interval * n_supplemental)
        remainder = index % (n_interval * n_supplemental)
        interval_idx = remainder // n_supplemental
        supplemental_idx = remainder % n_supplemental

        return cls(
            modality=ScreeningModality(modality_idx),
            interval_months=intervals[interval_idx],
            supplemental=SupplementalAction(supplemental_idx),
        )

    @classmethod
    def total_actions(cls) -> int:
        """Total number of possible discrete actions."""
        return len(ScreeningModality) * len(ScreeningInterval) * len(SupplementalAction)
