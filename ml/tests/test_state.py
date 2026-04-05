# made by murari ambati
"""Tests for state encoder models."""

import pytest
import torch

from screenroute.state.history_encoder import ScreeningHistoryEncoder
from screenroute.state.density_estimator import DensityEstimator
from screenroute.state.state_aggregator import StateAggregator


class TestHistoryEncoder:
    def test_forward_shape(self, history_sequence, history_mask, device):
        model = ScreeningHistoryEncoder().to(device)
        output = model(
            history_sequence.to(device),
            history_mask.to(device),
        )
        assert output.shape == (history_sequence.shape[0], 128)

    def test_empty_history(self, device):
        model = ScreeningHistoryEncoder().to(device)
        seq = torch.zeros(2, 10, 10, device=device)
        mask = torch.zeros(2, 10, device=device)
        output = model(seq, mask)
        assert output.shape == (2, 128)


class TestDensityEstimator:
    def test_forward_shape(self, device):
        model = DensityEstimator(input_dim=768).to(device)
        features = torch.randn(4, 768, device=device)
        output = model(features)
        assert "density_logits" in output
        assert output["density_logits"].shape == (4, 4)


class TestStateAggregator:
    def test_forward_shape(self, device):
        model = StateAggregator().to(device)
        inputs = {
            "history": torch.randn(4, 128, device=device),
            "risk": torch.randn(4, 64, device=device),
            "density": torch.randn(4, 32, device=device),
            "temporal": torch.randn(4, 64, device=device),
            "population": torch.randn(4, 32, device=device),
        }
        output = model(inputs)
        assert output.shape == (4, 256)
