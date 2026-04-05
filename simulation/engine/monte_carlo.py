# made by murari ambati
"""Monte Carlo simulation engine for screening policy evaluation.

Runs forward simulations of screening trajectories using the world model,
evaluating policies over a population to estimate benefit-harm trade-offs.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, Callable

import numpy as np


@dataclass
class SimulationConfig:
    """Configuration for Monte Carlo simulation."""
    num_trajectories: int = 10000
    max_horizon_years: int = 30
    time_step_months: int = 12
    discount_factor: float = 0.99
    seed: int = 42
    parallel_workers: int = 4


@dataclass
class TrajectoryResult:
    """Result from a single simulated trajectory."""
    patient_id: str
    steps: int
    total_reward: float
    cancer_detected: bool
    detection_time_step: int | None = None
    false_positives: int = 0
    total_screens: int = 0
    interval_cancer: bool = False
    benefit_score: float = 0.0
    harm_score: float = 0.0
    actions_taken: list[int] = field(default_factory=list)


@dataclass
class SimulationResult:
    """Aggregate results from Monte Carlo simulation."""
    trajectories: list[TrajectoryResult]
    mean_reward: float
    std_reward: float
    cancer_detection_rate: float
    interval_cancer_rate: float
    mean_false_positives: float
    mean_screens: float
    mean_benefit: float
    mean_harm: float
    runtime_seconds: float
    config: SimulationConfig


class MonteCarloSimulator:
    """Monte Carlo engine for screening policy evaluation.

    Simulates patient trajectories through the screening process
    using a world model for state transitions and a policy for action selection.
    """

    def __init__(self, config: SimulationConfig | None = None):
        self.config = config or SimulationConfig()
        self.rng = np.random.RandomState(self.config.seed)

    def simulate(
        self,
        initial_states: np.ndarray,
        policy_fn: Callable[[np.ndarray], int],
        transition_fn: Callable[[np.ndarray, int], tuple[np.ndarray, dict]],
        reward_fn: Callable[[np.ndarray, int, np.ndarray], float],
    ) -> SimulationResult:
        """Run Monte Carlo simulation over a population.

        Args:
            initial_states: (N, state_dim) initial belief states.
            policy_fn: Maps state → action index.
            transition_fn: Maps (state, action) → (next_state, info).
            reward_fn: Maps (state, action, next_state) → reward.
        """
        start_time = time.time()
        max_steps = (self.config.max_horizon_years * 12) // self.config.time_step_months
        trajectories = []

        n_patients = min(len(initial_states), self.config.num_trajectories)

        for i in range(n_patients):
            state = initial_states[i].copy()
            traj = TrajectoryResult(patient_id=f"sim_{i:06d}", steps=0, total_reward=0.0, cancer_detected=False)
            discount = 1.0

            for t in range(max_steps):
                action = policy_fn(state)
                next_state, info = transition_fn(state, action)
                reward = reward_fn(state, action, next_state)

                traj.total_reward += discount * reward
                discount *= self.config.discount_factor
                traj.steps = t + 1
                traj.actions_taken.append(action)

                if action > 0:  # Any screening action
                    traj.total_screens += 1

                if info.get("cancer_detected"):
                    traj.cancer_detected = True
                    traj.detection_time_step = t
                    traj.benefit_score += info.get("detection_benefit", 1.0)

                if info.get("false_positive"):
                    traj.false_positives += 1
                    traj.harm_score += info.get("fp_harm", 0.1)

                if info.get("interval_cancer"):
                    traj.interval_cancer = True

                state = next_state

            trajectories.append(traj)

        elapsed = time.time() - start_time
        return self._aggregate(trajectories, elapsed)

    def _aggregate(
        self,
        trajectories: list[TrajectoryResult],
        runtime: float,
    ) -> SimulationResult:
        """Aggregate individual trajectory results."""
        rewards = [t.total_reward for t in trajectories]
        n = len(trajectories)

        return SimulationResult(
            trajectories=trajectories,
            mean_reward=float(np.mean(rewards)),
            std_reward=float(np.std(rewards)),
            cancer_detection_rate=sum(t.cancer_detected for t in trajectories) / max(n, 1),
            interval_cancer_rate=sum(t.interval_cancer for t in trajectories) / max(n, 1),
            mean_false_positives=float(np.mean([t.false_positives for t in trajectories])),
            mean_screens=float(np.mean([t.total_screens for t in trajectories])),
            mean_benefit=float(np.mean([t.benefit_score for t in trajectories])),
            mean_harm=float(np.mean([t.harm_score for t in trajectories])),
            runtime_seconds=runtime,
            config=self.config,
        )

    def simulate_single_patient(
        self,
        initial_state: np.ndarray,
        policy_fn: Callable[[np.ndarray], int],
        transition_fn: Callable[[np.ndarray, int], tuple[np.ndarray, dict]],
        reward_fn: Callable[[np.ndarray, int, np.ndarray], float],
        num_rollouts: int = 1000,
    ) -> list[TrajectoryResult]:
        """Run multiple rollouts for a single patient (for confidence intervals)."""
        results = []
        max_steps = (self.config.max_horizon_years * 12) // self.config.time_step_months

        for r in range(num_rollouts):
            state = initial_state.copy()
            traj = TrajectoryResult(patient_id=f"rollout_{r:06d}", steps=0, total_reward=0.0, cancer_detected=False)

            for t in range(max_steps):
                action = policy_fn(state)
                next_state, info = transition_fn(state, action)
                reward = reward_fn(state, action, next_state)
                traj.total_reward += reward
                traj.steps = t + 1

                if action > 0:
                    traj.total_screens += 1
                if info.get("cancer_detected"):
                    traj.cancer_detected = True
                    traj.detection_time_step = t

                state = next_state

            results.append(traj)

        return results
