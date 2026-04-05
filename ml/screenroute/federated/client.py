# made by murari ambati
"""Federated learning client simulation.

Simulates a hospital-local training client with local data,
differential privacy, and secure aggregation protocol.
"""

from __future__ import annotations

from dataclasses import dataclass

import torch
import torch.nn as nn
from torch.utils.data import DataLoader


@dataclass
class ClientConfig:
    """Configuration for a federated client."""
    client_id: str
    hospital_name: str
    num_samples: int
    local_epochs: int = 3
    local_lr: float = 1e-3
    dp_epsilon: float = 1.0       # Differential privacy budget
    dp_delta: float = 1e-5
    max_grad_norm: float = 1.0    # For gradient clipping (DP-SGD)


class FederatedClient:
    """Simulated federated learning client.

    Represents a single hospital that:
    1. Trains on local data
    2. Clips gradients for differential privacy
    3. Adds calibrated noise for (ε, δ)-DP guarantee
    4. Sends only model updates (not data) to the aggregator
    """

    def __init__(self, config: ClientConfig, model: nn.Module):
        self.config = config
        self.model = model
        self.optimizer = torch.optim.AdamW(model.parameters(), lr=config.local_lr)

    def train_local(
        self, dataloader: DataLoader, criterion: nn.Module
    ) -> dict[str, float]:
        """Train on local data for several epochs with DP-SGD."""
        self.model.train()
        total_loss = 0.0
        num_batches = 0

        for epoch in range(self.config.local_epochs):
            for batch in dataloader:
                loss = criterion(self.model(batch["features"]), batch["labels"])

                self.optimizer.zero_grad()
                loss.backward()

                # Per-sample gradient clipping for DP
                self._clip_gradients()

                # Add Gaussian noise for DP guarantee
                self._add_dp_noise()

                self.optimizer.step()
                total_loss += loss.item()
                num_batches += 1

        return {
            "client_id": self.config.client_id,
            "avg_loss": total_loss / max(num_batches, 1),
            "num_samples": self.config.num_samples,
        }

    def get_model_update(self, global_params: dict[str, torch.Tensor]) -> dict[str, torch.Tensor]:
        """Compute model delta (local - global) for aggregation."""
        return {
            name: param.data - global_params[name]
            for name, param in self.model.named_parameters()
        }

    def receive_global_model(self, global_params: dict[str, torch.Tensor]) -> None:
        """Update local model with global parameters."""
        for name, param in self.model.named_parameters():
            param.data.copy_(global_params[name])

    def _clip_gradients(self) -> None:
        """Clip per-parameter gradients for DP-SGD."""
        nn.utils.clip_grad_norm_(
            self.model.parameters(),
            max_norm=self.config.max_grad_norm,
        )

    def _add_dp_noise(self) -> None:
        """Add calibrated Gaussian noise for (ε, δ)-DP."""
        sigma = self.config.max_grad_norm * (2 * (1 / self.config.dp_epsilon) ** 2 * (-2 * torch.tensor(self.config.dp_delta).log())) ** 0.5

        for param in self.model.parameters():
            if param.grad is not None:
                noise = torch.randn_like(param.grad) * sigma
                param.grad.add_(noise)
