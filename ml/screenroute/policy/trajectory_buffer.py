# made by murari ambati
"""Trajectory buffer for policy training.

Stores and manages screening episode trajectories for on-policy
reinforcement learning with experience batching.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import torch


@dataclass
class Trajectory:
    """A single screening trajectory (episode) for a patient."""
    states: list[torch.Tensor] = field(default_factory=list)
    actions: list[int] = field(default_factory=list)
    rewards: list[float] = field(default_factory=list)
    log_probs: list[float] = field(default_factory=list)
    values: list[float] = field(default_factory=list)
    constraint_costs: list[float] = field(default_factory=list)
    dones: list[bool] = field(default_factory=list)

    def add_step(
        self,
        state: torch.Tensor,
        action: int,
        reward: float,
        log_prob: float,
        value: float,
        constraint_cost: float = 0.0,
        done: bool = False,
    ) -> None:
        self.states.append(state)
        self.actions.append(action)
        self.rewards.append(reward)
        self.log_probs.append(log_prob)
        self.values.append(value)
        self.constraint_costs.append(constraint_cost)
        self.dones.append(done)

    def to_tensors(self, device: torch.device | None = None) -> dict[str, torch.Tensor]:
        """Convert trajectory to batched tensors."""
        dev = device or self.states[0].device
        return {
            "states": torch.stack(self.states).to(dev),
            "actions": torch.tensor(self.actions, dtype=torch.long, device=dev),
            "rewards": torch.tensor(self.rewards, dtype=torch.float32, device=dev),
            "log_probs": torch.tensor(self.log_probs, dtype=torch.float32, device=dev),
            "values": torch.tensor(self.values, dtype=torch.float32, device=dev),
            "constraint_costs": torch.tensor(self.constraint_costs, dtype=torch.float32, device=dev),
            "dones": torch.tensor(self.dones, dtype=torch.float32, device=dev),
        }

    def __len__(self) -> int:
        return len(self.states)


class TrajectoryBuffer:
    """Buffer for collecting and batching multiple screening trajectories."""

    def __init__(self, max_trajectories: int = 1000):
        self.max_trajectories = max_trajectories
        self.trajectories: list[Trajectory] = []

    def add_trajectory(self, trajectory: Trajectory) -> None:
        self.trajectories.append(trajectory)
        if len(self.trajectories) > self.max_trajectories:
            self.trajectories.pop(0)

    def get_batch(self, device: torch.device | None = None) -> dict[str, torch.Tensor]:
        """Concatenate all trajectories into a single batch."""
        all_tensors = [t.to_tensors(device) for t in self.trajectories]

        return {
            key: torch.cat([t[key] for t in all_tensors], dim=0)
            for key in all_tensors[0]
        }

    def clear(self) -> None:
        self.trajectories.clear()

    @property
    def total_steps(self) -> int:
        return sum(len(t) for t in self.trajectories)

    def __len__(self) -> int:
        return len(self.trajectories)
