# made by murari ambati
"""
Benchmark: Monte Carlo simulation convergence and throughput.

Measures wall-clock time and statistical convergence of the MC engine
for varying numbers of trajectories and horizon lengths.
"""

import time
import statistics
from dataclasses import dataclass

import numpy as np


@dataclass
class SimBenchmarkResult:
    n_trajectories: int
    horizon_years: int
    total_time_sec: float
    time_per_trajectory_ms: float
    mean_benefit: float
    std_benefit: float
    convergence_ratio: float  # std / mean — lower = more converged


def benchmark_monte_carlo(
    trajectory_counts: list[int] | None = None,
    horizon: int = 30,
    n_repeats: int = 5,
) -> list[SimBenchmarkResult]:
    """Benchmark MC simulation convergence."""
    if trajectory_counts is None:
        trajectory_counts = [100, 500, 1_000, 5_000, 10_000]

    results = []

    for n_traj in trajectory_counts:
        times = []
        benefits = []

        for _ in range(n_repeats):
            start = time.perf_counter()
            run_benefits = _mock_simulation(n_traj, horizon)
            elapsed = time.perf_counter() - start
            times.append(elapsed)
            benefits.append(np.mean(run_benefits))

        mean_time = statistics.mean(times)
        mean_benefit = statistics.mean(benefits)
        std_benefit = statistics.stdev(benefits) if len(benefits) > 1 else 0

        results.append(
            SimBenchmarkResult(
                n_trajectories=n_traj,
                horizon_years=horizon,
                total_time_sec=round(mean_time, 4),
                time_per_trajectory_ms=round(mean_time / n_traj * 1000, 4),
                mean_benefit=round(mean_benefit, 4),
                std_benefit=round(std_benefit, 4),
                convergence_ratio=round(std_benefit / max(mean_benefit, 1e-8), 6),
            )
        )

    return results


def _mock_simulation(n_trajectories: int, horizon: int) -> np.ndarray:
    """Simulates MC trajectories for benchmarking."""
    benefits = np.zeros(n_trajectories)

    for i in range(n_trajectories):
        cancer_onset = np.random.exponential(scale=50)
        detection_year = min(cancer_onset, horizon)
        screening_benefit = max(0, 1 - detection_year / horizon)
        harm = np.random.uniform(0, 0.1) * (horizon / 30)
        benefits[i] = screening_benefit - harm

    return benefits


if __name__ == "__main__":
    results = benchmark_monte_carlo()
    print(f"{'Trajectories':>12} | {'Time (s)':>10} | {'Per-traj (ms)':>14} | {'Mean Benefit':>13} | {'Conv. Ratio':>12}")
    print("-" * 70)
    for r in results:
        print(
            f"{r.n_trajectories:>12} | {r.total_time_sec:>10.4f} | "
            f"{r.time_per_trajectory_ms:>14.4f} | {r.mean_benefit:>13.4f} | {r.convergence_ratio:>12.6f}"
        )
