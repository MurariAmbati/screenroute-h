# made by murari ambati
#!/usr/bin/env python3
"""
Run the complete ScreenRoute benchmark suite.

Usage:
    python scripts/run_benchmarks.py [--output results.json]
"""

import argparse
import asyncio
import json
import sys
from dataclasses import asdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


def run_all_benchmarks(output_path: Path | None = None) -> dict:
    """Run all benchmark suites and collect results."""
    from benchmarks.bench_risk_models import benchmark_risk_ensemble
    from benchmarks.bench_simulation import benchmark_monte_carlo
    from benchmarks.bench_policy import benchmark_mcts_planner

    results = {}

    print("=" * 60)
    print("ScreenRoute Benchmark Suite")
    print("=" * 60)

    # 1. Risk Model Ensemble
    print("\n[1/3] Risk Model Ensemble...")
    risk_results = benchmark_risk_ensemble(n_runs=50)
    results["risk_ensemble"] = [asdict(r) for r in risk_results]
    for r in risk_results:
        print(f"  batch={r.batch_size}: {r.mean_latency_ms:.3f}ms, {r.throughput_per_sec:.0f}/s")

    # 2. Monte Carlo Simulation
    print("\n[2/3] Monte Carlo Simulation...")
    sim_results = benchmark_monte_carlo(n_repeats=3)
    results["monte_carlo"] = [asdict(r) for r in sim_results]
    for r in sim_results:
        print(f"  n={r.n_trajectories}: {r.total_time_sec:.4f}s, conv={r.convergence_ratio:.6f}")

    # 3. MCTS Policy
    print("\n[3/3] MCTS Policy Planner...")
    mcts_results = benchmark_mcts_planner(n_repeats=10)
    results["mcts_planner"] = [asdict(r) for r in mcts_results]
    for r in mcts_results:
        print(f"  sims={r.n_simulations}: {r.mean_planning_time_ms:.3f}ms, {r.rollouts_per_sec:.0f}/s")

    print("\n" + "=" * 60)
    print("Benchmark suite complete.")

    if output_path:
        with open(output_path, "w") as f:
            json.dump(results, f, indent=2)
        print(f"Results saved to {output_path}")

    return results


def main():
    parser = argparse.ArgumentParser(description="Run ScreenRoute benchmarks")
    parser.add_argument("--output", type=Path, help="Save results to JSON file")
    args = parser.parse_args()
    run_all_benchmarks(output_path=args.output)


if __name__ == "__main__":
    main()
