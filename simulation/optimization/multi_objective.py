# made by murari ambati
"""Multi-Objective Optimization for screening policy design.

NSGA-II based multi-objective optimizer that finds Pareto-optimal screening
policies balancing competing objectives: cancer detection, cost, radiation
exposure, overdiagnosis, and health equity.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any

import numpy as np


@dataclass
class PolicyGenome:
    """Genetic encoding of a screening policy.

    Each gene represents a screening interval (months) for an age bracket
    and risk stratum, plus modality choice.
    """
    # Screening intervals by age bracket (40-49, 50-59, 60-69, 70-79)
    intervals: list[int] = field(default_factory=lambda: [24, 12, 12, 24])
    # Risk-stratified modifiers (low, average, high, very_high)
    risk_modifiers: list[float] = field(default_factory=lambda: [1.5, 1.0, 0.5, 0.5])
    # Modality choice per risk level (0=mammogram, 1=mammo+US, 2=mammo+MRI)
    modalities: list[int] = field(default_factory=lambda: [0, 0, 1, 2])
    # Start age for screening
    start_age: int = 40
    # Stop age for screening
    stop_age: int = 75
    # Whether to use supplemental screening for dense breasts
    supplemental_dense: bool = True

    def to_vector(self) -> np.ndarray:
        vals = (
            self.intervals + self.risk_modifiers + self.modalities
            + [self.start_age, self.stop_age, int(self.supplemental_dense)]
        )
        return np.array(vals, dtype=float)

    @classmethod
    def from_vector(cls, vec: np.ndarray) -> "PolicyGenome":
        return cls(
            intervals=[max(6, int(v)) for v in vec[0:4]],
            risk_modifiers=[max(0.25, float(v)) for v in vec[4:8]],
            modalities=[int(np.clip(v, 0, 2)) for v in vec[8:12]],
            start_age=int(np.clip(vec[12], 30, 50)),
            stop_age=int(np.clip(vec[13], 65, 80)),
            supplemental_dense=bool(vec[14] > 0.5),
        )


@dataclass
class ObjectiveValues:
    """Multi-objective evaluation of a screening policy."""
    cancer_detection_rate: float  # Maximize
    early_stage_fraction: float  # Maximize (stage I/II at detection)
    overdiagnosis_rate: float  # Minimize
    total_cost_per_capita: float  # Minimize
    radiation_dose_mgy: float  # Minimize
    false_positive_rate: float  # Minimize
    equity_gap: float  # Minimize (max disparity across demographics)
    life_years_gained: float  # Maximize

    def to_minimize_vector(self) -> np.ndarray:
        """Convert to all-minimize objectives (negate maximization targets)."""
        return np.array([
            -self.cancer_detection_rate,
            -self.early_stage_fraction,
            self.overdiagnosis_rate,
            self.total_cost_per_capita,
            self.radiation_dose_mgy,
            self.false_positive_rate,
            self.equity_gap,
            -self.life_years_gained,
        ])


def dominates(a: np.ndarray, b: np.ndarray) -> bool:
    """Check if solution a Pareto-dominates solution b (all-minimize)."""
    return bool(np.all(a <= b) and np.any(a < b))


def fast_non_dominated_sort(
    objectives: list[np.ndarray],
) -> list[list[int]]:
    """NSGA-II fast non-dominated sorting."""
    n = len(objectives)
    domination_count = [0] * n
    dominated_set: list[list[int]] = [[] for _ in range(n)]
    fronts: list[list[int]] = [[]]

    for i in range(n):
        for j in range(i + 1, n):
            if dominates(objectives[i], objectives[j]):
                dominated_set[i].append(j)
                domination_count[j] += 1
            elif dominates(objectives[j], objectives[i]):
                dominated_set[j].append(i)
                domination_count[i] += 1

        if domination_count[i] == 0:
            fronts[0].append(i)

    k = 0
    while fronts[k]:
        next_front: list[int] = []
        for i in fronts[k]:
            for j in dominated_set[i]:
                domination_count[j] -= 1
                if domination_count[j] == 0:
                    next_front.append(j)
        k += 1
        fronts.append(next_front)

    return [f for f in fronts if f]


def crowding_distance(
    objectives: list[np.ndarray], front: list[int]
) -> dict[int, float]:
    """Compute crowding distance for a Pareto front."""
    if len(front) <= 2:
        return {idx: float("inf") for idx in front}

    n_obj = len(objectives[0])
    distances: dict[int, float] = {idx: 0.0 for idx in front}

    for m in range(n_obj):
        sorted_front = sorted(front, key=lambda i: objectives[i][m])
        obj_range = objectives[sorted_front[-1]][m] - objectives[sorted_front[0]][m]
        if obj_range == 0:
            continue

        distances[sorted_front[0]] = float("inf")
        distances[sorted_front[-1]] = float("inf")

        for k in range(1, len(sorted_front) - 1):
            distances[sorted_front[k]] += (
                objectives[sorted_front[k + 1]][m] - objectives[sorted_front[k - 1]][m]
            ) / obj_range

    return distances


class PolicyEvaluator:
    """Evaluate a screening policy using simplified population model."""

    def __init__(self, seed: int = 42):
        self.rng = np.random.default_rng(seed)

    def evaluate(self, genome: PolicyGenome) -> ObjectiveValues:
        """Simplified policy evaluation (in production, uses digital twin)."""
        # Map genome to approximate outcomes

        # More frequent screening -> higher detection but more cost/FP/radiation
        avg_interval = np.mean(genome.intervals)
        risk_adjusted_interval = avg_interval * np.mean(genome.risk_modifiers)

        # Detection rate (inverse relationship with interval)
        detection = 0.6 + 0.3 * (1 - risk_adjusted_interval / 36)
        detection = np.clip(detection, 0.3, 0.95)

        # Early stage fraction
        early_stage = 0.5 + 0.3 * (1 - risk_adjusted_interval / 36)
        early_stage = np.clip(early_stage, 0.3, 0.9)

        # Cost scales with screening frequency and modality
        modality_costs = [200, 350, 700]  # mammo, mammo+US, mammo+MRI
        avg_modality_cost = np.mean([modality_costs[m] for m in genome.modalities])
        screening_years = genome.stop_age - genome.start_age
        n_screens = screening_years * 12 / risk_adjusted_interval
        cost = avg_modality_cost * n_screens

        # Radiation dose
        radiation = n_screens * 3.7  # mGy per mammogram

        # False positive rate
        fp_rate = 0.05 + 0.03 * (36 / max(risk_adjusted_interval, 6))
        fp_rate = np.clip(fp_rate, 0.02, 0.15)

        # Overdiagnosis (more screening = more overdiagnosis)
        overdiagnosis = 0.05 + 0.1 * (1 - risk_adjusted_interval / 36)
        overdiagnosis = np.clip(overdiagnosis, 0.02, 0.20)

        # Equity gap (uniform policies have larger gaps)
        risk_variance = np.var(genome.risk_modifiers)
        equity_gap = max(0, 0.15 - 0.3 * risk_variance)

        # Life-years gained
        life_years = detection * early_stage * 5.0 - overdiagnosis * 0.5

        # Add noise for realism
        noise = self.rng.normal(0, 0.01, 8)

        return ObjectiveValues(
            cancer_detection_rate=float(np.clip(detection + noise[0], 0, 1)),
            early_stage_fraction=float(np.clip(early_stage + noise[1], 0, 1)),
            overdiagnosis_rate=float(np.clip(overdiagnosis + noise[2], 0, 1)),
            total_cost_per_capita=float(max(0, cost + noise[3] * 100)),
            radiation_dose_mgy=float(max(0, radiation + noise[4])),
            false_positive_rate=float(np.clip(fp_rate + noise[5], 0, 1)),
            equity_gap=float(np.clip(equity_gap + noise[6], 0, 1)),
            life_years_gained=float(max(0, life_years + noise[7])),
        )


class NSGAII:
    """NSGA-II multi-objective optimizer for screening policies."""

    def __init__(
        self,
        population_size: int = 100,
        n_generations: int = 200,
        crossover_prob: float = 0.9,
        mutation_prob: float = 0.1,
        seed: int = 42,
    ):
        self.pop_size = population_size
        self.n_gen = n_generations
        self.crossover_prob = crossover_prob
        self.mutation_prob = mutation_prob
        self.rng = np.random.default_rng(seed)
        self.evaluator = PolicyEvaluator(seed)

    def _initialize_population(self) -> list[PolicyGenome]:
        population = []
        for _ in range(self.pop_size):
            genome = PolicyGenome(
                intervals=[int(self.rng.integers(6, 36)) for _ in range(4)],
                risk_modifiers=[float(self.rng.uniform(0.25, 2.0)) for _ in range(4)],
                modalities=[int(self.rng.integers(0, 3)) for _ in range(4)],
                start_age=int(self.rng.integers(30, 51)),
                stop_age=int(self.rng.integers(65, 81)),
                supplemental_dense=bool(self.rng.random() > 0.5),
            )
            population.append(genome)
        return population

    def _crossover(self, p1: PolicyGenome, p2: PolicyGenome) -> tuple[PolicyGenome, PolicyGenome]:
        if self.rng.random() > self.crossover_prob:
            return p1, p2

        v1, v2 = p1.to_vector(), p2.to_vector()
        # SBX crossover
        eta = 20
        u = self.rng.random(len(v1))
        beta = np.where(u <= 0.5, (2 * u) ** (1 / (eta + 1)), (1 / (2 * (1 - u))) ** (1 / (eta + 1)))
        c1 = 0.5 * ((1 + beta) * v1 + (1 - beta) * v2)
        c2 = 0.5 * ((1 - beta) * v1 + (1 + beta) * v2)

        return PolicyGenome.from_vector(c1), PolicyGenome.from_vector(c2)

    def _mutate(self, genome: PolicyGenome) -> PolicyGenome:
        v = genome.to_vector()
        for i in range(len(v)):
            if self.rng.random() < self.mutation_prob:
                v[i] += self.rng.normal(0, 0.1 * abs(v[i]) + 0.1)
        return PolicyGenome.from_vector(v)

    def optimize(self) -> dict[str, Any]:
        """Run NSGA-II optimization."""
        population = self._initialize_population()
        all_objectives: list[ObjectiveValues] = []

        for gen in range(self.n_gen):
            # Evaluate population
            obj_values = [self.evaluator.evaluate(g) for g in population]
            obj_vectors = [o.to_minimize_vector() for o in obj_values]

            # Create offspring
            offspring: list[PolicyGenome] = []
            indices = list(range(len(population)))
            self.rng.shuffle(indices)

            for i in range(0, len(indices) - 1, 2):
                c1, c2 = self._crossover(population[indices[i]], population[indices[i + 1]])
                offspring.append(self._mutate(c1))
                offspring.append(self._mutate(c2))

            # Evaluate offspring
            off_values = [self.evaluator.evaluate(g) for g in offspring]
            off_vectors = [o.to_minimize_vector() for o in off_values]

            # Combine parent + offspring
            combined = population + offspring
            combined_obj = obj_vectors + off_vectors
            combined_values = obj_values + off_values

            # Non-dominated sorting + crowding distance selection
            fronts = fast_non_dominated_sort(combined_obj)
            new_population: list[PolicyGenome] = []
            new_obj_values: list[ObjectiveValues] = []

            for front in fronts:
                if len(new_population) + len(front) <= self.pop_size:
                    for idx in front:
                        new_population.append(combined[idx])
                        new_obj_values.append(combined_values[idx])
                else:
                    distances = crowding_distance(combined_obj, front)
                    sorted_front = sorted(front, key=lambda i: distances[i], reverse=True)
                    remaining = self.pop_size - len(new_population)
                    for idx in sorted_front[:remaining]:
                        new_population.append(combined[idx])
                        new_obj_values.append(combined_values[idx])
                    break

            population = new_population
            all_objectives = new_obj_values

        # Final non-dominated sorting for Pareto front
        final_obj = [o.to_minimize_vector() for o in all_objectives]
        fronts = fast_non_dominated_sort(final_obj)
        pareto_front = [
            {"genome": population[i], "objectives": all_objectives[i]}
            for i in fronts[0]
        ]

        return {
            "pareto_front": pareto_front,
            "n_pareto_solutions": len(pareto_front),
            "n_generations": self.n_gen,
            "population_size": self.pop_size,
        }
