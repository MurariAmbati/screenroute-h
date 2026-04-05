# made by murari ambati
"""Tests for utility modules."""

import pytest
import numpy as np
import torch
from pathlib import Path

from screenroute.utils.metrics import compute_auc, compute_screening_metrics, compute_net_benefit
from screenroute.utils.reproducibility import set_seed, get_device, log_environment
from screenroute.utils.data_loading import ScreeningRecord, ScreeningDataset


class TestMetrics:
    def test_auc_perfect(self):
        labels = np.array([0, 0, 1, 1])
        scores = np.array([0.1, 0.2, 0.8, 0.9])
        assert compute_auc(labels, scores) == 1.0

    def test_auc_random(self):
        np.random.seed(42)
        labels = np.random.randint(0, 2, 1000)
        scores = np.random.rand(1000)
        auc = compute_auc(labels, scores)
        assert 0.4 <= auc <= 0.6  # Should be ~0.5 for random

    def test_net_benefit(self):
        labels = np.array([1, 0, 1, 0, 1])
        scores = np.array([0.9, 0.1, 0.8, 0.2, 0.7])
        nb = compute_net_benefit(labels, scores, threshold=0.5)
        assert isinstance(nb, float)


class TestReproducibility:
    def test_seed_deterministic(self):
        set_seed(42)
        a = torch.randn(10)
        set_seed(42)
        b = torch.randn(10)
        assert torch.allclose(a, b)

    def test_device(self):
        device = get_device(prefer_gpu=False)
        assert device == torch.device("cpu")

    def test_log_environment(self):
        info = log_environment()
        assert "torch" in info
        assert "python" in info


class TestDataLoading:
    def test_screening_dataset(self):
        records = [
            ScreeningRecord(
                patient_id="P001",
                demographics={"age": 50.0, "bmi": 25.0},
                risk_factors={"family_hx": 1.0},
                label={"cancer_5y": 0.0},
            ),
            ScreeningRecord(
                patient_id="P002",
                demographics={"age": 60.0, "bmi": 28.0},
                risk_factors={"family_hx": 0.0},
                label={"cancer_5y": 1.0},
            ),
        ]
        dataset = ScreeningDataset(records)
        assert len(dataset) == 2
        item = dataset[0]
        assert "features" in item
        assert "label_cancer_5y" in item
