# made by murari ambati
"""Stage 5c: Federated learning simulation across synthetic sites."""

from __future__ import annotations

import argparse
from pathlib import Path

import torch
import torch.nn as nn

from screenroute.federated.client import FederatedClient
from screenroute.federated.aggregator import FederatedAggregator
from screenroute.federated.drift_detector import DriftDetector
from screenroute.federated.privacy import PrivacyAccountant
from screenroute.risk.bcsc_model import BCSCRiskModel
from screenroute.utils.reproducibility import set_seed, get_device


def simulate_federated_training(
    num_sites: int = 5,
    rounds: int = 50,
    local_epochs: int = 3,
    strategy: str = "fedavg",
    privacy_budget: float = 10.0,
    noise_multiplier: float = 1.0,
) -> dict:
    """Run federated learning simulation."""
    device = get_device()

    # Global model
    global_model = BCSCRiskModel().to(device)

    # Create federated clients (one per site)
    clients = []
    for site_id in range(num_sites):
        client = FederatedClient(
            client_id=f"site_{site_id}",
            model=BCSCRiskModel().to(device),
            noise_multiplier=noise_multiplier,
            max_grad_norm=1.0,
        )
        clients.append(client)

    # Aggregator
    aggregator = FederatedAggregator(strategy=strategy)

    # Privacy accountant
    accountant = PrivacyAccountant(
        noise_multiplier=noise_multiplier,
        sample_rate=1.0 / num_sites,
        target_delta=1e-5,
    )

    # Drift detector
    drift_detector = DriftDetector(feature_dim=10, window_size=100)

    results = {"rounds": [], "privacy_spent": []}

    for round_idx in range(rounds):
        # Check privacy budget
        epsilon = accountant.get_epsilon()
        if epsilon > privacy_budget:
            print(f"Privacy budget exhausted at round {round_idx} (ε={epsilon:.2f})")
            break

        # Distribute global model to clients
        global_state = global_model.state_dict()
        client_updates = []

        for client in clients:
            client.model.load_state_dict(global_state)
            # Simulate local training (requires actual data loaders per site)
            update = global_state  # Placeholder: actual local_train() would return delta
            client_updates.append(update)

        # Aggregate
        aggregated = aggregator.aggregate(
            client_updates,
            weights=[1.0 / num_sites] * num_sites,
        )
        global_model.load_state_dict(aggregated)

        # Track privacy
        accountant.step()
        epsilon = accountant.get_epsilon()

        results["rounds"].append(round_idx)
        results["privacy_spent"].append(epsilon)

        if (round_idx + 1) % 10 == 0:
            print(f"Round {round_idx+1}/{rounds}: ε={epsilon:.2f}")

    return results


def main():
    parser = argparse.ArgumentParser(description="Federated learning simulation")
    parser.add_argument("--num-sites", type=int, default=5)
    parser.add_argument("--rounds", type=int, default=50)
    parser.add_argument("--local-epochs", type=int, default=3)
    parser.add_argument("--strategy", type=str, default="fedavg", choices=["fedavg", "fedprox", "fedbn"])
    parser.add_argument("--privacy-budget", type=float, default=10.0)
    parser.add_argument("--noise-multiplier", type=float, default=1.0)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--output-dir", type=str, default="outputs/federated")
    args = parser.parse_args()

    set_seed(args.seed)
    print(f"Simulating federated learning: {args.num_sites} sites, {args.strategy}")
    print("NOTE: Requires per-site data partitions for realistic simulation")


if __name__ == "__main__":
    main()
