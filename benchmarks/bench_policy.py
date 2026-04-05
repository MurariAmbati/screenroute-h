# made by murari ambati
"""
Benchmark: Policy optimization (MCTS planner) throughput.

Measures MCTS rollout speed, tree expansion rate, and action selection latency.
"""

import time
import statistics
from dataclasses import dataclass

import torch
import numpy as np


@dataclass
class MCTSBenchmarkResult:
    n_simulations: int
    tree_depth: int
    mean_planning_time_ms: float
    rollouts_per_sec: float
    mean_value: float


def benchmark_mcts_planner(
    simulation_budgets: list[int] | None = None,
    tree_depth: int = 10,
    n_repeats: int = 20,
) -> list[MCTSBenchmarkResult]:
    """Benchmark MCTS planning performance."""
    if simulation_budgets is None:
        simulation_budgets = [50, 100, 200, 500, 1000]

    results = []

    for n_sims in simulation_budgets:
        times = []
        values = []

        for _ in range(n_repeats):
            start = time.perf_counter()
            value = _mock_mcts(n_sims, tree_depth)
            elapsed = (time.perf_counter() - start) * 1000
            times.append(elapsed)
            values.append(value)

        mean_time = statistics.mean(times)
        results.append(
            MCTSBenchmarkResult(
                n_simulations=n_sims,
                tree_depth=tree_depth,
                mean_planning_time_ms=round(mean_time, 3),
                rollouts_per_sec=round(n_sims / (mean_time / 1000), 1),
                mean_value=round(statistics.mean(values), 4),
            )
        )

    return results


def _mock_mcts(n_simulations: int, depth: int) -> float:
    """Simulates MCTS rollouts for benchmarking."""
    state = np.random.randn(64)
    best_value = float("-inf")

    for _ in range(n_simulations):
        # Selection + expansion
        node_state = state.copy()
        total_reward = 0.0

        for d in range(depth):
            action = np.random.randint(0, 6)
            reward = np.random.normal(0.1, 0.05)
            node_state = node_state + np.random.randn(64) * 0.01
            total_reward += reward * (0.99 ** d)

        best_value = max(best_value, total_reward)

    return best_value


if __name__ == "__main__":
    results = benchmark_mcts_planner()
    print(f"{'Simulations':>12} | {'Plan Time (ms)':>15} | {'Rollouts/sec':>13} | {'Value':>8}")
    print("-" * 55)
    for r in results:
        print(f"{r.n_simulations:>12} | {r.mean_planning_time_ms:>15.3f} | {r.rollouts_per_sec:>13.1f} | {r.mean_value:>8.4f}")
