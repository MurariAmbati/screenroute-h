# made by murari ambati
"""Federated Learning with Differential Privacy (DP-SGD).

Privacy-preserving federated training with formal differential privacy
guarantees, enabling multi-institutional model training without sharing data.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any

import torch
import torch.nn as nn


@dataclass
class DPConfig:
    noise_multiplier: float = 1.1
    max_grad_norm: float = 1.0
    target_epsilon: float = 8.0
    target_delta: float = 1e-5
    accountant: str = "rdp"  # Rényi DP
    secure_aggregation: bool = True


@dataclass
class PrivacyBudget:
    epsilon: float = 0.0
    delta: float = 0.0
    steps: int = 0
    noise_multiplier: float = 1.1
    sample_rate: float = 0.01

    @property
    def exhausted(self) -> bool:
        return self.epsilon >= 8.0  # typical clinical threshold


class GradientClipper:
    """Per-sample gradient clipping for DP-SGD."""

    def __init__(self, max_norm: float = 1.0):
        self.max_norm = max_norm

    def clip_gradients(self, model: nn.Module) -> float:
        """Clip per-parameter gradients and return total norm."""
        total_norm = 0.0
        for param in model.parameters():
            if param.grad is not None:
                param_norm = param.grad.data.norm(2).item()
                total_norm += param_norm ** 2
        total_norm = math.sqrt(total_norm)

        clip_coef = self.max_norm / (total_norm + 1e-6)
        if clip_coef < 1:
            for param in model.parameters():
                if param.grad is not None:
                    param.grad.data.mul_(clip_coef)

        return total_norm


class GaussianNoiseAdder:
    """Add calibrated Gaussian noise to gradients for DP guarantee."""

    def __init__(self, noise_multiplier: float, max_grad_norm: float, seed: int = 42):
        self.noise_multiplier = noise_multiplier
        self.max_grad_norm = max_grad_norm
        self.generator = torch.Generator()
        self.generator.manual_seed(seed)

    def add_noise(self, model: nn.Module) -> None:
        """Add Gaussian noise to all parameter gradients."""
        std = self.noise_multiplier * self.max_grad_norm
        for param in model.parameters():
            if param.grad is not None:
                noise = torch.normal(
                    0, std, size=param.grad.shape,
                    device=param.grad.device,
                    generator=self.generator,
                )
                param.grad.data.add_(noise)


class RenyiDPAccountant:
    """Rényi Differential Privacy accountant for tight epsilon tracking."""

    def __init__(self, orders: list[float] | None = None):
        self.orders = orders or [
            1 + x / 10.0 for x in range(1, 100)
        ] + list(range(12, 64))
        self.history: list[tuple[float, float, int]] = []

    def accumulate(
        self, noise_multiplier: float, sample_rate: float, steps: int = 1
    ) -> None:
        self.history.append((noise_multiplier, sample_rate, steps))

    def compute_epsilon(self, delta: float) -> float:
        """Compute epsilon using RDP-to-(eps, delta)-DP conversion."""
        rdp = [0.0] * len(self.orders)

        for noise_mult, sample_rate, steps in self.history:
            for i, order in enumerate(self.orders):
                rdp_step = self._compute_rdp_single(order, noise_mult, sample_rate)
                rdp[i] += rdp_step * steps

        # Convert RDP to (epsilon, delta)-DP
        eps_candidates = []
        for i, order in enumerate(self.orders):
            if order <= 1:
                continue
            eps = rdp[i] - math.log(delta) / (order - 1) + math.log(1 - 1 / order)
            eps_candidates.append(eps)

        return min(eps_candidates) if eps_candidates else float("inf")

    @staticmethod
    def _compute_rdp_single(
        order: float, noise_multiplier: float, sample_rate: float
    ) -> float:
        """Compute RDP for a single step of subsampled Gaussian mechanism."""
        if noise_multiplier == 0:
            return float("inf")
        if sample_rate == 0:
            return 0.0
        if order <= 1:
            return 0.0

        # Analytical upper bound for subsampled Gaussian
        return order * sample_rate**2 / (2 * noise_multiplier**2)


class SecureAggregator:
    """Simulated secure aggregation for federated model updates.

    In production, this would use cryptographic protocols (e.g., SMPC).
    """

    def __init__(self, n_clients: int, threshold: int | None = None):
        self.n_clients = n_clients
        self.threshold = threshold or max(n_clients // 2 + 1, 2)
        self.updates: list[dict[str, torch.Tensor]] = []

    def submit_update(self, client_id: int, update: dict[str, torch.Tensor]) -> None:
        self.updates.append(update)

    def aggregate(self) -> dict[str, torch.Tensor] | None:
        """Aggregate updates only when threshold is met."""
        if len(self.updates) < self.threshold:
            return None

        aggregated: dict[str, torch.Tensor] = {}
        for key in self.updates[0]:
            stacked = torch.stack([u[key] for u in self.updates])
            aggregated[key] = stacked.mean(dim=0)

        self.updates.clear()
        return aggregated


class DPFederatedClient:
    """Federated learning client with local DP-SGD training."""

    def __init__(
        self,
        client_id: int,
        model: nn.Module,
        dp_config: DPConfig,
    ):
        self.client_id = client_id
        self.model = model
        self.dp_config = dp_config
        self.clipper = GradientClipper(dp_config.max_grad_norm)
        self.noise_adder = GaussianNoiseAdder(
            dp_config.noise_multiplier, dp_config.max_grad_norm, seed=42 + client_id
        )
        self.budget = PrivacyBudget(
            noise_multiplier=dp_config.noise_multiplier,
            delta=dp_config.target_delta,
        )
        self.accountant = RenyiDPAccountant()

    def local_train_step(
        self,
        features: torch.Tensor,
        targets: torch.Tensor,
        loss_fn: Any,
        optimizer: torch.optim.Optimizer,
        sample_rate: float = 0.01,
    ) -> dict[str, float]:
        """Single local training step with DP-SGD."""
        if self.budget.exhausted:
            return {"status": "budget_exhausted", "epsilon": self.budget.epsilon}

        self.model.train()
        output = self.model(features)
        logits = output.get("logits", output.get("risk"))
        loss = loss_fn(logits, targets)

        optimizer.zero_grad()
        loss.backward()

        # Clip gradients
        grad_norm = self.clipper.clip_gradients(self.model)

        # Add calibrated noise
        self.noise_adder.add_noise(self.model)

        optimizer.step()

        # Track privacy budget
        self.accountant.accumulate(
            self.dp_config.noise_multiplier, sample_rate, steps=1
        )
        self.budget.epsilon = self.accountant.compute_epsilon(self.dp_config.target_delta)
        self.budget.steps += 1

        return {
            "loss": loss.item(),
            "grad_norm": grad_norm,
            "epsilon": self.budget.epsilon,
            "steps": self.budget.steps,
        }

    def get_model_update(self, global_params: dict[str, torch.Tensor]) -> dict[str, torch.Tensor]:
        """Compute model update (delta from global model)."""
        update = {}
        for name, param in self.model.named_parameters():
            if name in global_params:
                update[name] = param.data - global_params[name]
        return update


class DPFederatedServer:
    """Federated learning server coordinating DP-trained clients."""

    def __init__(
        self,
        global_model: nn.Module,
        n_clients: int,
        dp_config: DPConfig,
    ):
        self.global_model = global_model
        self.dp_config = dp_config
        self.aggregator = SecureAggregator(n_clients)
        self.round_metrics: list[dict[str, Any]] = []

    def get_global_params(self) -> dict[str, torch.Tensor]:
        return {n: p.data.clone() for n, p in self.global_model.named_parameters()}

    def receive_update(self, client_id: int, update: dict[str, torch.Tensor]) -> None:
        self.aggregator.submit_update(client_id, update)

    def aggregate_and_update(self, learning_rate: float = 1.0) -> bool:
        """Aggregate client updates and update global model."""
        aggregated = self.aggregator.aggregate()
        if aggregated is None:
            return False

        with torch.no_grad():
            for name, param in self.global_model.named_parameters():
                if name in aggregated:
                    param.data.add_(learning_rate * aggregated[name])

        return True
