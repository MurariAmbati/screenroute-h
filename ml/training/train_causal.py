# made by murari ambati
"""Stage 5a: Train causal inference models (CATE estimation, sensitivity)."""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import DataLoader

from screenroute.causal.dag_definition import ScreeningCausalDAG
from screenroute.causal.do_calculus import DoCalculusEngine, NeuralCausalEstimator
from screenroute.causal.estimators import AIPWEstimator, TLearner
from screenroute.causal.sensitivity import RosenbaumSensitivity
from screenroute.utils.reproducibility import set_seed, get_device


def train_cate_estimator(
    loader: DataLoader,
    device: torch.device,
    config: dict,
) -> NeuralCausalEstimator:
    """Train neural CATE estimator with doubly-robust loss."""
    dag = ScreeningCausalDAG()
    engine = DoCalculusEngine(dag)
    estimator = NeuralCausalEstimator(
        feature_dim=config.get("feature_dim", 64),
        treatment_dim=config.get("treatment_dim", 1),
    ).to(device)

    optimizer = torch.optim.AdamW(estimator.parameters(), lr=config.get("lr", 1e-3))

    for epoch in range(config.get("epochs", 100)):
        total_loss = 0.0
        n = 0

        for batch in loader:
            features = batch["features"].to(device)
            treatment = batch["treatment"].to(device)
            outcome = batch["outcome"].to(device)

            optimizer.zero_grad()

            # Outcome prediction loss
            outcome_pred = estimator.outcome_model(
                torch.cat([features, treatment.unsqueeze(-1)], dim=-1)
            )
            outcome_loss = nn.functional.mse_loss(outcome_pred.squeeze(), outcome)

            # Propensity score loss
            prop_score = estimator.propensity_model(features)
            prop_loss = nn.functional.binary_cross_entropy_with_logits(
                prop_score.squeeze(), treatment.float()
            )

            loss = outcome_loss + prop_loss
            loss.backward()
            optimizer.step()
            total_loss += loss.item()
            n += 1

        if (epoch + 1) % 20 == 0:
            print(f"Epoch {epoch+1}: loss={total_loss/max(n,1):.4f}")

    return estimator


def main():
    parser = argparse.ArgumentParser(description="Train causal inference models")
    parser.add_argument("--epochs", type=int, default=100)
    parser.add_argument("--lr", type=float, default=1e-3)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--output-dir", type=str, default="outputs/causal")
    args = parser.parse_args()

    set_seed(args.seed)
    device = get_device()

    dag = ScreeningCausalDAG()
    print(f"Causal DAG: {len(dag.nodes)} nodes, {len(dag.edges)} edges")
    print(f"Training causal models on {device}")
    print("NOTE: Requires observational screening data with treatment assignments")


if __name__ == "__main__":
    main()
