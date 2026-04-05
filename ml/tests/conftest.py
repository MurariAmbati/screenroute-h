# made by murari ambati
"""Test fixtures for ML tests."""

import pytest
import torch
import numpy as np


@pytest.fixture
def device():
    return torch.device("cpu")


@pytest.fixture
def batch_size():
    return 4


@pytest.fixture
def risk_features(batch_size):
    """Random risk factor features."""
    return torch.randn(batch_size, 10)


@pytest.fixture
def history_sequence(batch_size):
    """Random screening history sequence."""
    return torch.randn(batch_size, 10, 10)  # (B, seq_len, feat_dim)


@pytest.fixture
def history_mask(batch_size):
    """History attention mask."""
    return torch.ones(batch_size, 10)


@pytest.fixture
def mammogram_image(batch_size):
    """Random mammogram image tensor."""
    return torch.randn(batch_size, 1, 224, 224)


@pytest.fixture
def state_vector(batch_size):
    """Random state vector."""
    return torch.randn(batch_size, 256)


@pytest.fixture
def action_vector(batch_size):
    """Random action vector."""
    return torch.randn(batch_size, 1)


@pytest.fixture
def binary_labels(batch_size):
    """Random binary labels."""
    return torch.randint(0, 2, (batch_size,)).float()


@pytest.fixture
def numpy_predictions():
    """Numpy predictions and labels for calibration tests."""
    np.random.seed(42)
    return np.random.rand(100), np.random.randint(0, 2, 100)
