# made by murari ambati
"""Tests for risk prediction models."""

import pytest
import torch

from screenroute.risk.bcsc_model import BCSCRiskModel
from screenroute.risk.gail_model import GailRiskModel
from screenroute.risk.tyrer_cuzick_model import TyrerCuzickModel
from screenroute.risk.ensemble import EnsembleRiskModel


class TestBCSCRiskModel:
    def test_forward_shape(self, risk_features, device):
        model = BCSCRiskModel().to(device)
        output = model(risk_features.to(device))
        assert "risk_5y" in output
        assert output["risk_5y"].shape == (risk_features.shape[0], 1)

    def test_output_range(self, risk_features, device):
        model = BCSCRiskModel().to(device)
        output = model(risk_features.to(device))
        probs = torch.sigmoid(output["risk_5y"])
        assert (probs >= 0).all() and (probs <= 1).all()


class TestGailRiskModel:
    def test_forward_shape(self, device):
        model = GailRiskModel().to(device)
        x = torch.randn(4, 7, device=device)
        output = model(x)
        assert "risk_5y" in output


class TestTyrerCuzickModel:
    def test_forward_shape(self, device):
        model = TyrerCuzickModel().to(device)
        x = torch.randn(4, 19, device=device)
        output = model(x)
        assert "risk_10y" in output


class TestEnsembleRiskModel:
    def test_forward_combines(self, device):
        model = EnsembleRiskModel().to(device)
        x = torch.randn(4, 10, device=device)
        output = model(x)
        assert "ensemble_risk" in output
        assert output["ensemble_risk"].shape[0] == 4
