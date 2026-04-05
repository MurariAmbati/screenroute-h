# made by murari ambati
"""Composite prediction head that combines all task-specific heads.

Provides a unified interface for running all prediction heads from
a single patient state vector.
"""

from __future__ import annotations

import torch
import torch.nn as nn

from screenroute.heads.interval_cancer import IntervalCancerHead
from screenroute.heads.multi_task_head import MultiTaskHead
from screenroute.heads.overdiagnosis import OverdiagnosisHead
from screenroute.heads.time_to_event import TimeToEventHead


class CompositeHead(nn.Module):
    """Composite prediction module combining all screening prediction heads.

    Provides a single forward pass that returns all relevant predictions
    for a given patient state, enabling efficient multi-objective evaluation.
    """

    def __init__(
        self,
        state_dim: int = 256,
    ):
        super().__init__()
        self.multi_task = MultiTaskHead(input_dim=state_dim)
        self.time_to_event = TimeToEventHead(input_dim=state_dim)
        self.interval_cancer = IntervalCancerHead(state_dim=state_dim)
        self.overdiagnosis = OverdiagnosisHead(state_dim=state_dim)

    def forward(
        self,
        state: torch.Tensor,
        screening_interval: torch.Tensor | None = None,
    ) -> dict[str, torch.Tensor]:
        """Run all prediction heads.

        Args:
            state: (batch, state_dim) patient state vector.
            screening_interval: (batch, 1) proposed interval in months.
        """
        results = {}

        # Multi-task predictions
        mt_out = self.multi_task(state)
        results.update(mt_out)

        # Survival analysis
        tte_out = self.time_to_event(state)
        results.update({f"tte_{k}": v for k, v in tte_out.items()})

        # Interval cancer (requires screening interval)
        if screening_interval is not None:
            ic_out = self.interval_cancer(state, screening_interval)
            results.update({f"ic_{k}": v for k, v in ic_out.items()})

        # Overdiagnosis
        od_out = self.overdiagnosis(state)
        results.update({f"od_{k}": v for k, v in od_out.items()})

        return results
