# made by murari ambati
"""Ensemble risk model that combines BCSC, Gail, and Tyrer-Cuzick predictions.

Uses a learned weighting network to combine heterogeneous risk estimates with
uncertainty-aware aggregation.
"""

from __future__ import annotations

import torch
import torch.nn as nn

from screenroute.risk.bcsc_model import BCSCRiskModel
from screenroute.risk.gail_model import GailRiskModel
from screenroute.risk.tyrer_cuzick_model import TyrerCuzickModel


class EnsembleRiskModel(nn.Module):
    """Learned ensemble of BCSC, Gail, and Tyrer-Cuzick risk models.

    Architecture:
        1. Each sub-model produces risk estimates independently.
        2. A meta-learner combines the sub-model outputs with patient features
           to produce a calibrated ensemble prediction.
        3. Uncertainty is quantified via MC dropout or deep ensemble variance.
    """

    def __init__(
        self,
        bcsc_ckpt: str | None = None,
        gail_ckpt: str | None = None,
        tc_ckpt: str | None = None,
        freeze_submodels: bool = True,
        meta_hidden: int = 64,
        dropout: float = 0.1,
    ):
        super().__init__()
        self.bcsc = BCSCRiskModel()
        self.gail = GailRiskModel()
        self.tyrer_cuzick = TyrerCuzickModel()

        if bcsc_ckpt:
            self.bcsc.load_state_dict(torch.load(bcsc_ckpt, weights_only=True))
        if gail_ckpt:
            self.gail.load_state_dict(torch.load(gail_ckpt, weights_only=True))
        if tc_ckpt:
            self.tyrer_cuzick.load_state_dict(torch.load(tc_ckpt, weights_only=True))

        if freeze_submodels:
            for model in [self.bcsc, self.gail, self.tyrer_cuzick]:
                for param in model.parameters():
                    param.requires_grad = False

        # Meta-learner input: 5 sub-model outputs + disagreement features
        # BCSC: risk_5y, risk_10y; Gail: risk_5y, risk_lifetime; TC: risk_10y, risk_lifetime, brca_prob
        meta_input_dim = 7 + 3  # 7 risk outputs + 3 disagreement features

        self.meta_learner = nn.Sequential(
            nn.Linear(meta_input_dim, meta_hidden),
            nn.GELU(),
            nn.Dropout(dropout),
            nn.Linear(meta_hidden, meta_hidden // 2),
            nn.GELU(),
            nn.Dropout(dropout),
        )

        self.ensemble_5y = nn.Sequential(nn.Linear(meta_hidden // 2, 1), nn.Sigmoid())
        self.ensemble_10y = nn.Sequential(nn.Linear(meta_hidden // 2, 1), nn.Sigmoid())
        self.ensemble_lifetime = nn.Sequential(nn.Linear(meta_hidden // 2, 1), nn.Sigmoid())

    def _compute_disagreement(
        self,
        bcsc_out: dict[str, torch.Tensor],
        gail_out: dict[str, torch.Tensor],
        tc_out: dict[str, torch.Tensor],
    ) -> torch.Tensor:
        """Compute inter-model disagreement features."""
        # 5-year disagreement (std of BCSC 5y vs Gail 5y)
        five_year = torch.cat([bcsc_out["risk_5y"], gail_out["risk_5y"]], dim=-1)
        disagree_5y = five_year.std(dim=-1, keepdim=True)

        # 10-year disagreement (std of BCSC 10y vs TC 10y)
        ten_year = torch.cat([bcsc_out["risk_10y"], tc_out["risk_10y"]], dim=-1)
        disagree_10y = ten_year.std(dim=-1, keepdim=True)

        # Lifetime disagreement
        lifetime = torch.cat([gail_out["risk_lifetime"], tc_out["risk_lifetime"]], dim=-1)
        disagree_lt = lifetime.std(dim=-1, keepdim=True)

        return torch.cat([disagree_5y, disagree_10y, disagree_lt], dim=-1)

    def forward(
        self,
        bcsc_input: torch.Tensor,
        gail_input: torch.Tensor,
        tc_input: torch.Tensor,
    ) -> dict[str, torch.Tensor]:
        bcsc_out = self.bcsc(bcsc_input)
        gail_out = self.gail(gail_input)
        tc_out = self.tyrer_cuzick(tc_input)

        disagreement = self._compute_disagreement(bcsc_out, gail_out, tc_out)

        # Concatenate all sub-model outputs
        combined = torch.cat([
            bcsc_out["risk_5y"],
            bcsc_out["risk_10y"],
            gail_out["risk_5y"],
            gail_out["risk_lifetime"],
            tc_out["risk_10y"],
            tc_out["risk_lifetime"],
            tc_out["brca_carrier_prob"],
            disagreement,
        ], dim=-1)

        h = self.meta_learner(combined)

        return {
            "ensemble_risk_5y": self.ensemble_5y(h),
            "ensemble_risk_10y": self.ensemble_10y(h),
            "ensemble_risk_lifetime": self.ensemble_lifetime(h),
            "sub_model_disagreement": disagreement,
            "bcsc_raw": bcsc_out,
            "gail_raw": gail_out,
            "tyrer_cuzick_raw": tc_out,
        }
