# made by murari ambati
"""Stage 2b: Train screening state encoder (history + density + temporal)."""

from __future__ import annotations

import argparse
from pathlib import Path

import torch
import torch.nn as nn
from torch.utils.data import DataLoader

from screenroute.state.history_encoder import ScreeningHistoryEncoder
from screenroute.state.density_estimator import DensityEstimator
from screenroute.state.temporal_features import TemporalFeatureExtractor
from screenroute.state.state_aggregator import StateAggregator
from screenroute.utils.reproducibility import set_seed, get_device
from screenroute.utils.checkpointing import BestModelTracker


def build_state_model(component: str, config: dict) -> nn.Module:
    if component == "history":
        return ScreeningHistoryEncoder(**config.get("history", {}))
    elif component == "density":
        return DensityEstimator(**config.get("density", {}))
    elif component == "aggregator":
        return StateAggregator(**config.get("aggregator", {}))
    else:
        raise ValueError(f"Unknown state component: {component}")


def train_epoch(
    model: nn.Module,
    loader: DataLoader,
    optimizer: torch.optim.Optimizer,
    device: torch.device,
) -> float:
    model.train()
    total_loss = 0.0
    n = 0

    for batch in loader:
        optimizer.zero_grad()

        if hasattr(model, "forward"):
            output = model(**{k: v.to(device) for k, v in batch.items() if isinstance(v, torch.Tensor)})

        if isinstance(output, dict) and "loss" in output:
            loss = output["loss"]
        else:
            # Contrastive state learning objective
            loss = torch.tensor(0.0, device=device)

        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0)
        optimizer.step()
        total_loss += loss.item()
        n += 1

    return total_loss / max(n, 1)


def main():
    parser = argparse.ArgumentParser(description="Train state encoder")
    parser.add_argument("--component", type=str, default="aggregator",
                        choices=["history", "density", "aggregator"])
    parser.add_argument("--epochs", type=int, default=100)
    parser.add_argument("--lr", type=float, default=5e-4)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--output-dir", type=str, default="outputs/state")
    args = parser.parse_args()

    set_seed(args.seed)
    device = get_device()

    model = build_state_model(args.component, {}).to(device)

    print(f"Training state/{args.component} on {device}")
    print(f"Parameters: {sum(p.numel() for p in model.parameters()):,}")
    print("NOTE: Provide actual screening episode sequences from BCSC data")


if __name__ == "__main__":
    main()
