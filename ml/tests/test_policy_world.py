# made by murari ambati
"""Tests for policy and world model."""

import pytest
import torch

from screenroute.policy.action_space import ScreeningActionSpace
from screenroute.policy.policy_network import PolicyNetwork
from screenroute.policy.reward_model import RewardModel
from screenroute.policy.benefit_harm import BenefitHarmAnalyzer, BenefitHarmProfile
from screenroute.world_model.screening_world_model import ScreeningWorldModel


class TestActionSpace:
    def test_total_actions(self):
        space = ScreeningActionSpace()
        assert space.total_actions == 150

    def test_decode_roundtrip(self):
        space = ScreeningActionSpace()
        for idx in [0, 1, 50, 149]:
            decoded = space.decode(idx)
            assert "modality" in decoded
            assert "interval" in decoded


class TestPolicyNetwork:
    def test_forward_shape(self, state_vector, device):
        model = PolicyNetwork().to(device)
        output = model(state_vector.to(device))
        assert "action" in output
        assert "value" in output
        assert "log_prob" in output

    def test_value_scalar(self, state_vector, device):
        model = PolicyNetwork().to(device)
        output = model(state_vector.to(device))
        assert output["value"].shape == (state_vector.shape[0], 1)


class TestRewardModel:
    def test_forward(self, state_vector, action_vector, device):
        model = RewardModel().to(device)
        output = model(state_vector.to(device), action_vector.to(device))
        assert "total_reward" in output


class TestBenefitHarmAnalyzer:
    def test_dominance(self):
        analyzer = BenefitHarmAnalyzer()
        p1 = BenefitHarmProfile(total_benefit=0.8, total_harm=0.2)
        p2 = BenefitHarmProfile(total_benefit=0.6, total_harm=0.3)
        assert analyzer.dominates(p1, p2)
        assert not analyzer.dominates(p2, p1)


class TestWorldModel:
    def test_step_shape(self, state_vector, action_vector, device):
        model = ScreeningWorldModel().to(device)
        result = model.step(
            state_vector.to(device),
            action_vector.to(device),
        )
        assert "next_state_mean" in result
        assert result["next_state_mean"].shape == state_vector.shape

    def test_initialize(self, device):
        model = ScreeningWorldModel().to(device)
        result = model.initialize(batch_size=2)
        assert "belief" in result
