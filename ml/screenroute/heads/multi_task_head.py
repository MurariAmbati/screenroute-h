# made by murari ambati
"""Multi-task prediction head combining all screening prediction objectives.

Simultaneously predicts risk, density, BI-RADS, interval cancer,
overdiagnosis, and time-to-event outcomes from shared representations.
"""

from __future__ import annotations

import torch
import torch.nn as nn


class MultiTaskHead(nn.Module):
    """Multi-task prediction head for unified screening prediction.

    Shares a common representation but has task-specific output layers.
    Uses uncertainty-based task weighting (Kendall et al., 2018) to
    automatically balance loss contributions.
    """

    def __init__(
        self,
        input_dim: int = 256,
        hidden_dim: int = 128,
        num_tasks: int = 6,
    ):
        super().__init__()
        self.num_tasks = num_tasks

        # Shared trunk
        self.shared = nn.Sequential(
            nn.Linear(input_dim, hidden_dim),
            nn.LayerNorm(hidden_dim),
            nn.GELU(),
        )

        # Task-specific heads
        self.risk_head = nn.Sequential(nn.Linear(hidden_dim, 32), nn.GELU(), nn.Linear(32, 1), nn.Sigmoid())
        self.density_head = nn.Sequential(nn.Linear(hidden_dim, 32), nn.GELU(), nn.Linear(32, 4))
        self.birads_head = nn.Sequential(nn.Linear(hidden_dim, 32), nn.GELU(), nn.Linear(32, 7))
        self.interval_cancer_head = nn.Sequential(nn.Linear(hidden_dim, 32), nn.GELU(), nn.Linear(32, 1), nn.Sigmoid())
        self.overdiagnosis_head = nn.Sequential(nn.Linear(hidden_dim, 32), nn.GELU(), nn.Linear(32, 1), nn.Sigmoid())
        self.tte_head = nn.Sequential(nn.Linear(hidden_dim, 32), nn.GELU(), nn.Linear(32, 1), nn.Softplus())

        # Learnable task uncertainty weights (log σ²)
        self.log_vars = nn.Parameter(torch.zeros(num_tasks))

    def forward(self, x: torch.Tensor) -> dict[str, torch.Tensor]:
        h = self.shared(x)
        return {
            "risk": self.risk_head(h),
            "density_logits": self.density_head(h),
            "birads_logits": self.birads_head(h),
            "interval_cancer_prob": self.interval_cancer_head(h),
            "overdiagnosis_prob": self.overdiagnosis_head(h),
            "time_to_event": self.tte_head(h),
        }

    def multi_task_loss(
        self,
        predictions: dict[str, torch.Tensor],
        targets: dict[str, torch.Tensor],
    ) -> dict[str, torch.Tensor]:
        """Compute uncertainty-weighted multi-task loss.

        Uses homoscedastic uncertainty to learn task weights:
        L = Σ_i [1/(2σ²_i) × L_i + log(σ_i)]
        """
        losses = {}

        # Binary cross-entropy tasks
        bce = nn.functional.binary_cross_entropy
        losses["risk"] = bce(predictions["risk"], targets["risk"])
        losses["interval_cancer"] = bce(predictions["interval_cancer_prob"], targets["interval_cancer"])
        losses["overdiagnosis"] = bce(predictions["overdiagnosis_prob"], targets["overdiagnosis"])

        # Classification tasks
        ce = nn.functional.cross_entropy
        losses["density"] = ce(predictions["density_logits"], targets["density"])
        losses["birads"] = ce(predictions["birads_logits"], targets["birads"])

        # Regression task
        losses["tte"] = nn.functional.mse_loss(predictions["time_to_event"], targets["time_to_event"])

        # Uncertainty-weighted total
        total_loss = torch.tensor(0.0, device=self.log_vars.device)
        for i, (name, loss) in enumerate(losses.items()):
            precision = torch.exp(-self.log_vars[i])
            total_loss = total_loss + precision * loss + self.log_vars[i]

        losses["total"] = total_loss
        losses["task_weights"] = torch.exp(-self.log_vars).detach()
        return losses
