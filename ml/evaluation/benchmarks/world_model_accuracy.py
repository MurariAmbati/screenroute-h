# made by murari ambati
"""Benchmark: World model prediction accuracy."""

from __future__ import annotations

import numpy as np
import torch
from dataclasses import dataclass


@dataclass
class WorldModelBenchmark:
    """World model prediction evaluation results."""
    transition_mse: float
    observation_accuracy: dict[str, float]
    reward_correlation: float
    multi_step_mse: dict[int, float]   # horizon → MSE
    belief_entropy: float


@torch.no_grad()
def benchmark_world_model(
    world_model: torch.nn.Module,
    test_trajectories: list[dict],
    device: torch.device,
    horizons: list[int] | None = None,
) -> WorldModelBenchmark:
    """Evaluate world model prediction quality.

    Tests single-step and multi-step prediction accuracy.
    """
    if horizons is None:
        horizons = [1, 3, 5, 10]

    world_model.eval()
    transition_errors = []
    obs_correct = {"birads": 0, "density": 0, "total": 0}
    reward_preds, reward_trues = [], []
    multi_step_mse: dict[int, list[float]] = {h: [] for h in horizons}

    for traj in test_trajectories:
        states = traj["states"].to(device)
        actions = traj["actions"].to(device)
        next_states = traj["next_states"].to(device)

        for t in range(len(states)):
            state = states[t].unsqueeze(0)
            action = actions[t].unsqueeze(0).unsqueeze(-1).float()

            result = world_model.step(state, action)
            pred_next = result["next_state_mean"]

            # Single-step error
            if t < len(next_states):
                error = (pred_next.squeeze() - next_states[t]).pow(2).mean().item()
                transition_errors.append(error)

            # Multi-step rollout
            rollout_state = state
            for h in horizons:
                if t + h <= len(states):
                    for step in range(h):
                        if t + step < len(actions):
                            a = actions[t + step].unsqueeze(0).unsqueeze(-1).float()
                            r = world_model.step(rollout_state, a)
                            rollout_state = r["next_state_mean"]
                    if t + h < len(next_states):
                        multi_error = (
                            rollout_state.squeeze() - next_states[t + h - 1]
                        ).pow(2).mean().item()
                        multi_step_mse[h].append(multi_error)

    return WorldModelBenchmark(
        transition_mse=float(np.mean(transition_errors)) if transition_errors else 0.0,
        observation_accuracy={
            k: v / max(obs_correct["total"], 1)
            for k, v in obs_correct.items() if k != "total"
        },
        reward_correlation=0.0,
        multi_step_mse={h: float(np.mean(v)) if v else 0.0 for h, v in multi_step_mse.items()},
        belief_entropy=0.0,
    )
