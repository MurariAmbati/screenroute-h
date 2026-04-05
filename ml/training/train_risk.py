# made by murari ambati
"""Stage 1: Train risk prediction models (BCSC, Gail, Tyrer-Cuzick, Ensemble)."""

from __future__ import annotations

import argparse
from pathlib import Path

import torch
import torch.nn as nn
from torch.utils.data import DataLoader

from screenroute.risk.bcsc_model import BCSCRiskModel
from screenroute.risk.gail_model import GailRiskModel
from screenroute.risk.tyrer_cuzick_model import TyrerCuzickModel
from screenroute.risk.ensemble import EnsembleRiskModel
from screenroute.utils.reproducibility import set_seed, get_device
from screenroute.utils.checkpointing import BestModelTracker, CheckpointMetadata
from screenroute.utils.metrics import compute_auc


def build_model(model_name: str, config: dict) -> nn.Module:
    """Factory for risk models."""
    models = {
        "bcsc": lambda: BCSCRiskModel(**config.get("bcsc", {})),
        "gail": lambda: GailRiskModel(**config.get("gail", {})),
        "tyrer_cuzick": lambda: TyrerCuzickModel(**config.get("tyrer_cuzick", {})),
        "ensemble": lambda: EnsembleRiskModel(**config.get("ensemble", {})),
    }
    if model_name not in models:
        raise ValueError(f"Unknown model: {model_name}. Choose from {list(models)}")
    return models[model_name]()


def train_epoch(
    model: nn.Module,
    loader: DataLoader,
    optimizer: torch.optim.Optimizer,
    device: torch.device,
) -> float:
    """Train for one epoch. Returns mean loss."""
    model.train()
    total_loss = 0.0
    n_batches = 0

    for batch in loader:
        features = batch["features"].to(device)
        labels = batch["label_cancer_5y"].to(device)

        optimizer.zero_grad()
        output = model(features)

        if isinstance(output, dict):
            loss = nn.functional.binary_cross_entropy_with_logits(
                output.get("risk_5y", output.get("logits")).squeeze(), labels
            )
        else:
            loss = nn.functional.binary_cross_entropy_with_logits(
                output.squeeze(), labels
            )

        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0)
        optimizer.step()

        total_loss += loss.item()
        n_batches += 1

    return total_loss / max(n_batches, 1)


@torch.no_grad()
def evaluate(
    model: nn.Module,
    loader: DataLoader,
    device: torch.device,
) -> dict[str, float]:
    """Evaluate model on validation set."""
    model.eval()
    all_scores, all_labels = [], []
    total_loss = 0.0
    n_batches = 0

    for batch in loader:
        features = batch["features"].to(device)
        labels = batch["label_cancer_5y"].to(device)

        output = model(features)
        if isinstance(output, dict):
            logits = output.get("risk_5y", output.get("logits")).squeeze()
        else:
            logits = output.squeeze()

        loss = nn.functional.binary_cross_entropy_with_logits(logits, labels)
        total_loss += loss.item()
        n_batches += 1

        all_scores.append(torch.sigmoid(logits).cpu().numpy())
        all_labels.append(labels.cpu().numpy())

    import numpy as np
    scores = np.concatenate(all_scores)
    labels = np.concatenate(all_labels)

    return {
        "val_loss": total_loss / max(n_batches, 1),
        "val_auc": compute_auc(labels, scores),
    }


def main():
    parser = argparse.ArgumentParser(description="Train risk prediction models")
    parser.add_argument("--model", type=str, default="bcsc", choices=["bcsc", "gail", "tyrer_cuzick", "ensemble"])
    parser.add_argument("--epochs", type=int, default=100)
    parser.add_argument("--lr", type=float, default=1e-3)
    parser.add_argument("--batch-size", type=int, default=256)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--output-dir", type=str, default="outputs/risk")
    args = parser.parse_args()

    set_seed(args.seed)
    device = get_device()
    output_dir = Path(args.output_dir)

    model = build_model(args.model, {}).to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=1e-4)
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=args.epochs)

    tracker = BestModelTracker(
        save_dir=output_dir / "checkpoints",
        metric_name="val_auc",
        mode="max",
    )

    print(f"Training {args.model} risk model on {device}")
    print(f"Parameters: {sum(p.numel() for p in model.parameters()):,}")

    # TODO: Replace with actual data loading from BCSC/EMBED datasets
    print("NOTE: Provide actual DataLoaders via ScreeningDataset")


if __name__ == "__main__":
    main()
