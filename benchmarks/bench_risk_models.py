# made by murari ambati
"""
Benchmark: Risk model ensemble inference latency and throughput.

Measures time to produce risk estimates across BCSC, Gail, Tyrer-Cuzick,
and the meta-learned ensemble for varying batch sizes.
"""

import time
import statistics
from dataclasses import dataclass

import torch
import numpy as np


@dataclass
class BenchmarkResult:
    name: str
    batch_size: int
    mean_latency_ms: float
    p95_latency_ms: float
    p99_latency_ms: float
    throughput_per_sec: float
    n_runs: int


def benchmark_risk_ensemble(
    batch_sizes: list[int] | None = None,
    n_warmup: int = 10,
    n_runs: int = 100,
) -> list[BenchmarkResult]:
    """Benchmark risk model ensemble inference."""
    if batch_sizes is None:
        batch_sizes = [1, 8, 32, 128, 512]

    results = []

    for bs in batch_sizes:
        # Simulate feature vectors (30 features per patient)
        features = np.random.randn(bs, 30).astype(np.float32)
        features_t = torch.from_numpy(features)

        # Warmup
        for _ in range(n_warmup):
            _ = _mock_ensemble_forward(features_t)

        # Timed runs
        latencies = []
        for _ in range(n_runs):
            start = time.perf_counter()
            _ = _mock_ensemble_forward(features_t)
            elapsed = (time.perf_counter() - start) * 1000  # ms
            latencies.append(elapsed)

        latencies.sort()
        mean_lat = statistics.mean(latencies)
        p95_idx = int(0.95 * len(latencies))
        p99_idx = int(0.99 * len(latencies))

        results.append(
            BenchmarkResult(
                name="risk_ensemble",
                batch_size=bs,
                mean_latency_ms=round(mean_lat, 3),
                p95_latency_ms=round(latencies[p95_idx], 3),
                p99_latency_ms=round(latencies[p99_idx], 3),
                throughput_per_sec=round(bs / (mean_lat / 1000), 1),
                n_runs=n_runs,
            )
        )

    return results


def _mock_ensemble_forward(x: torch.Tensor) -> torch.Tensor:
    """Simulates the ensemble forward pass for benchmarking."""
    # BCSC branch
    bcsc = torch.sigmoid(x @ torch.randn(x.shape[1], 1))
    # Gail branch
    gail = torch.sigmoid(x @ torch.randn(x.shape[1], 1))
    # TC branch
    tc = torch.sigmoid(x @ torch.randn(x.shape[1], 1))
    # Meta-learner
    stacked = torch.cat([bcsc, gail, tc], dim=-1)
    ensemble = stacked.mean(dim=-1, keepdim=True)
    return ensemble


if __name__ == "__main__":
    results = benchmark_risk_ensemble()
    print(f"{'Batch':>6} | {'Mean (ms)':>10} | {'P95 (ms)':>10} | {'P99 (ms)':>10} | {'Throughput':>12}")
    print("-" * 60)
    for r in results:
        print(f"{r.batch_size:>6} | {r.mean_latency_ms:>10.3f} | {r.p95_latency_ms:>10.3f} | {r.p99_latency_ms:>10.3f} | {r.throughput_per_sec:>10.1f}/s")
