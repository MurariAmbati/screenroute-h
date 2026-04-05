# made by murari ambati
"""Platt scaling for probability calibration.

Post-hoc calibration using logistic regression on model outputs
to produce well-calibrated probabilities.
"""

from __future__ import annotations

import numpy as np
import torch
import torch.nn as nn
import torch.optim as optim


class PlattScaling(nn.Module):
    """Platt scaling: learns a logistic transformation a*z + b.

    Maps raw model logits/scores to calibrated probabilities using
    a two-parameter logistic function fitted on a calibration set.
    """

    def __init__(self):
        super().__init__()
        self.a = nn.Parameter(torch.tensor(1.0))
        self.b = nn.Parameter(torch.tensor(0.0))

    def forward(self, logits: torch.Tensor) -> torch.Tensor:
        """Apply Platt scaling: P(y=1|z) = σ(a*z + b)."""
        return torch.sigmoid(self.a * logits + self.b)

    def fit(
        self,
        logits: torch.Tensor,
        labels: torch.Tensor,
        lr: float = 0.01,
        max_iter: int = 1000,
        tol: float = 1e-7,
    ) -> None:
        """Fit Platt scaling parameters on calibration data."""
        optimizer = optim.LBFGS([self.a, self.b], lr=lr, max_iter=max_iter)

        def closure():
            optimizer.zero_grad()
            calibrated = self.forward(logits)
            loss = nn.functional.binary_cross_entropy(calibrated, labels.float())
            loss.backward()
            return loss

        prev_loss = float("inf")
        for _ in range(10):
            loss = optimizer.step(closure)
            if abs(prev_loss - loss.item()) < tol:
                break
            prev_loss = loss.item()


class TemperatureScaling(nn.Module):
    """Temperature scaling for multi-class calibration.

    Learns a single temperature parameter T that softens/sharpens
    the softmax distribution: P(y=k|x) = softmax(z/T).
    """

    def __init__(self):
        super().__init__()
        self.temperature = nn.Parameter(torch.tensor(1.5))

    def forward(self, logits: torch.Tensor) -> torch.Tensor:
        """Apply temperature scaling."""
        return logits / self.temperature.clamp(min=0.01)

    def fit(
        self,
        logits: torch.Tensor,
        labels: torch.Tensor,
        lr: float = 0.01,
        max_iter: int = 200,
    ) -> None:
        """Fit temperature on calibration data."""
        optimizer = optim.LBFGS([self.temperature], lr=lr, max_iter=max_iter)

        def closure():
            optimizer.zero_grad()
            scaled = self.forward(logits)
            loss = nn.functional.cross_entropy(scaled, labels)
            loss.backward()
            return loss

        optimizer.step(closure)
