# made by murari ambati
"""Stage 3: Train POMDP world model (transition, observation, reward, belief)."""

from __future__ import annotations

import argparse
from pathlib import Path

import torch
from torch.utils.data import DataLoader

from screenroute.world_model.screening_world_model import ScreeningWorldModel
from screenroute.utils.reproducibility import set_seed, get_device
from screenroute.utils.checkpointing import BestModelTracker


def train_epoch(
    world_model: ScreeningWorldModel,
    loader: DataLoader,
    optimizer: torch.optim.Optimizer,
    device: torch.device,
    kl_weight: float = 0.1,
) -> dict[str, float]:
    """Train world model for one epoch.

    Uses reconstruction loss (next-state prediction + observation prediction)
    plus KL regularization for the latent belief space.
    """
    world_model.train()
    total_loss = 0.0
    total_transition = 0.0
    total_observation = 0.0
    total_kl = 0.0
    n = 0

    for batch in loader:
        states = batch["state"].to(device)
        actions = batch["action"].to(device)
        next_states = batch["next_state"].to(device)
        observations = batch["observation"].to(device)
        rewards = batch["reward"].to(device)

        optimizer.zero_grad()

        # Forward pass through world model
        step_result = world_model.step(states, actions)

        # Transition loss: predict next state
        transition_loss = torch.nn.functional.mse_loss(
            step_result["next_state_mean"], next_states
        )

        # Observation loss: predict what we'd observe
        obs_pred = step_result.get("observation", {})
        obs_loss = torch.tensor(0.0, device=device)
        if "birads_logits" in obs_pred and "birads" in batch:
            obs_loss += torch.nn.functional.cross_entropy(
                obs_pred["birads_logits"], batch["birads"].to(device)
            )

        # KL regularization
        kl_loss = world_model.compute_kl_loss(
            step_result["next_state_mean"],
            step_result["next_state_logvar"],
        )

        loss = transition_loss + obs_loss + kl_weight * kl_loss

        loss.backward()
        torch.nn.utils.clip_grad_norm_(world_model.parameters(), max_norm=5.0)
        optimizer.step()

        total_loss += loss.item()
        total_transition += transition_loss.item()
        total_observation += obs_loss.item()
        total_kl += kl_loss.item()
        n += 1

    return {
        "loss": total_loss / max(n, 1),
        "transition_loss": total_transition / max(n, 1),
        "observation_loss": total_observation / max(n, 1),
        "kl_loss": total_kl / max(n, 1),
    }


def main():
    parser = argparse.ArgumentParser(description="Train POMDP world model")
    parser.add_argument("--epochs", type=int, default=200)
    parser.add_argument("--lr", type=float, default=3e-4)
    parser.add_argument("--kl-weight", type=float, default=0.1)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--output-dir", type=str, default="outputs/world_model")
    args = parser.parse_args()

    set_seed(args.seed)
    device = get_device()

    world_model = ScreeningWorldModel().to(device)
    optimizer = torch.optim.AdamW(world_model.parameters(), lr=args.lr, weight_decay=1e-5)

    print(f"Training POMDP world model on {device}")
    print(f"Parameters: {sum(p.numel() for p in world_model.parameters()):,}")
    print("NOTE: Requires screening episode trajectories with (s_t, a_t, s_{t+1}, o_{t+1}, r_t)")


if __name__ == "__main__":
    main()
