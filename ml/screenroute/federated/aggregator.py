# made by murari ambati
"""Federated aggregation server.

Implements FedAvg, FedProx, and FedBN aggregation strategies
for combining model updates from multiple hospital clients.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum

import torch
import torch.nn as nn


class AggregationStrategy(Enum):
    FEDAVG = "fedavg"
    FEDPROX = "fedprox"
    FEDBN = "fedbn"      # Federated with local batch norm


@dataclass
class AggregationResult:
    """Result of a federated aggregation round."""
    round_number: int
    num_clients: int
    aggregation_strategy: str
    avg_client_loss: float
    global_loss: float | None = None
    convergence_metric: float = 0.0


class FederatedAggregator:
    """Federated aggregation server.

    Orchestrates:
    1. Broadcasting global model to clients
    2. Collecting model updates from clients
    3. Aggregating updates (weighted by sample count)
    4. Evaluating global model quality
    5. Detecting convergence and client drift
    """

    def __init__(
        self,
        global_model: nn.Module,
        strategy: AggregationStrategy = AggregationStrategy.FEDAVG,
        num_rounds: int = 50,
        min_clients_per_round: int = 3,
    ):
        self.global_model = global_model
        self.strategy = strategy
        self.num_rounds = num_rounds
        self.min_clients = min_clients_per_round
        self.round_history: list[AggregationResult] = []

    def get_global_params(self) -> dict[str, torch.Tensor]:
        """Get current global model parameters."""
        return {name: param.data.clone() for name, param in self.global_model.named_parameters()}

    def aggregate(
        self,
        client_updates: list[dict[str, torch.Tensor]],
        client_weights: list[float],
    ) -> AggregationResult:
        """Aggregate client model updates into global model.

        Args:
            client_updates: List of model deltas from each client.
            client_weights: Sample count weights for each client.
        """
        total_weight = sum(client_weights)
        normalized_weights = [w / total_weight for w in client_weights]

        if self.strategy == AggregationStrategy.FEDAVG:
            self._fedavg_aggregate(client_updates, normalized_weights)
        elif self.strategy == AggregationStrategy.FEDBN:
            self._fedbn_aggregate(client_updates, normalized_weights)
        else:
            self._fedavg_aggregate(client_updates, normalized_weights)

        round_num = len(self.round_history) + 1
        result = AggregationResult(
            round_number=round_num,
            num_clients=len(client_updates),
            aggregation_strategy=self.strategy.value,
            avg_client_loss=0.0,  # Computed externally
        )
        self.round_history.append(result)
        return result

    def _fedavg_aggregate(
        self,
        updates: list[dict[str, torch.Tensor]],
        weights: list[float],
    ) -> None:
        """FedAvg: weighted average of client model updates."""
        global_params = self.get_global_params()

        for name, param in self.global_model.named_parameters():
            aggregated_delta = sum(
                w * update[name] for w, update in zip(weights, updates)
            )
            param.data = global_params[name] + aggregated_delta

    def _fedbn_aggregate(
        self,
        updates: list[dict[str, torch.Tensor]],
        weights: list[float],
    ) -> None:
        """FedBN: average all parameters except batch norm statistics."""
        global_params = self.get_global_params()

        for name, param in self.global_model.named_parameters():
            # Skip batch norm parameters (keep local)
            if "bn" in name or "norm" in name:
                continue
            aggregated_delta = sum(
                w * update[name] for w, update in zip(weights, updates)
            )
            param.data = global_params[name] + aggregated_delta
