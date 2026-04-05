# made by murari ambati
"""
Agent-based model (ABM) for population-level screening simulation.

Each agent represents a patient with autonomous decision-making about
screening adherence, incorporating social networks, beliefs, access
barriers, and behavioral economics.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class AgentState(str, Enum):
    HEALTHY = "healthy"
    PRECLINICAL = "preclinical"
    CLINICAL = "clinical"
    DIAGNOSED = "diagnosed"
    TREATED = "treated"
    DECEASED = "deceased"


class AdherenceBehavior(str, Enum):
    ALWAYS = "always"  # Always screens on time
    USUALLY = "usually"  # ~80% adherence
    SOMETIMES = "sometimes"  # ~50% adherence
    RARELY = "rarely"  # ~20% adherence
    NEVER = "never"  # Never screens


@dataclass
class PatientAgent:
    """An autonomous agent representing a patient in the screening system."""

    agent_id: str
    age: float = 40.0
    sex: str = "F"
    race_ethnicity: str = "white"
    state: AgentState = AgentState.HEALTHY

    # Risk factors
    breast_density: str = "b"
    family_history: bool = False
    genetic_risk: float = 1.0
    bmi: float = 25.0
    prior_biopsies: int = 0
    hrt_use: bool = False

    # Behavioral factors
    adherence: AdherenceBehavior = AdherenceBehavior.USUALLY
    health_literacy: float = 0.7  # 0-1 scale
    trust_in_healthcare: float = 0.7
    screening_anxiety: float = 0.3
    perceived_risk: float = 0.5  # subjective risk perception

    # Social network
    social_connections: list[str] = field(default_factory=list)
    social_influence_weight: float = 0.3

    # Access / SDoH
    has_insurance: bool = True
    distance_to_facility_km: float = 10.0
    income_level: str = "middle"
    zip_code: str = ""

    # Screening history
    last_screening_age: float | None = None
    total_screenings: int = 0
    false_positives: int = 0

    # Disease
    preclinical_onset_age: float | None = None
    tumor_growth_rate: float = 0.0
    current_tumor_size_mm: float = 0.0

    def decide_to_screen(self, rng: random.Random) -> bool:
        """Autonomous screening decision based on agent attributes."""
        base_prob = {
            AdherenceBehavior.ALWAYS: 0.95,
            AdherenceBehavior.USUALLY: 0.80,
            AdherenceBehavior.SOMETIMES: 0.50,
            AdherenceBehavior.RARELY: 0.20,
            AdherenceBehavior.NEVER: 0.02,
        }[self.adherence]

        # Modifiers
        prob = base_prob

        # False positive experience reduces adherence
        if self.false_positives > 0:
            prob *= 0.85 ** self.false_positives

        # Distance barrier
        if self.distance_to_facility_km > 30:
            prob *= 0.7
        elif self.distance_to_facility_km > 50:
            prob *= 0.5

        # Insurance
        if not self.has_insurance:
            prob *= 0.4

        # Health literacy
        prob *= (0.5 + 0.5 * self.health_literacy)

        # Trust
        prob *= (0.3 + 0.7 * self.trust_in_healthcare)

        # Anxiety can go either way
        if self.screening_anxiety > 0.7:
            prob *= 0.8

        return rng.random() < min(prob, 1.0)

    def social_influence(self, neighbors: list[PatientAgent]) -> None:
        """Update beliefs based on social network experiences."""
        if not neighbors:
            return

        screened_neighbors = sum(1 for n in neighbors if n.total_screenings > 0)
        screening_norm = screened_neighbors / len(neighbors) if neighbors else 0.5

        # Adjust perceived risk toward social norm
        self.perceived_risk = (
            (1 - self.social_influence_weight) * self.perceived_risk
            + self.social_influence_weight * screening_norm
        )


@dataclass
class ABMStatistics:
    total_agents: int = 0
    screening_rate: float = 0.0
    cancer_detection_rate: float = 0.0
    stage_distribution: dict[str, int] = field(default_factory=dict)
    adherence_by_race: dict[str, float] = field(default_factory=dict)
    adherence_by_income: dict[str, float] = field(default_factory=dict)
    geographic_disparity: float = 0.0
    mean_age_at_diagnosis: float = 0.0
    interval_cancer_rate: float = 0.0


class AgentBasedModel:
    """
    Population-level agent-based model for screening equity analysis.
    
    Simulates heterogeneous patient populations with realistic behavioral
    patterns, social networks, and structural barriers to assess screening
    policy impact on different demographic groups.
    """

    def __init__(self, seed: int = 42):
        self.agents: dict[str, PatientAgent] = {}
        self.rng = random.Random(seed)
        self.time: float = 0.0
        self.time_step: float = 1.0  # years
        self.stats_history: list[ABMStatistics] = []

    def create_population(
        self,
        n_agents: int = 10000,
        demographics: dict[str, float] | None = None,
    ) -> None:
        """Generate a synthetic population with realistic demographics."""
        if demographics is None:
            demographics = {
                "white": 0.60, "black": 0.13, "hispanic": 0.18,
                "asian": 0.06, "other": 0.03,
            }

        for i in range(n_agents):
            race = self.rng.choices(
                list(demographics.keys()),
                weights=list(demographics.values()),
            )[0]

            age = self.rng.gauss(55, 10)
            age = max(30, min(80, age))

            agent = PatientAgent(
                agent_id=f"agent_{i:06d}",
                age=age,
                race_ethnicity=race,
                breast_density=self.rng.choice(["a", "b", "c", "d"]),
                family_history=self.rng.random() < 0.15,
                bmi=max(18, self.rng.gauss(28, 6)),
                adherence=self.rng.choices(
                    list(AdherenceBehavior),
                    weights=[0.15, 0.35, 0.25, 0.15, 0.10],
                )[0],
                health_literacy=max(0, min(1, self.rng.gauss(0.6, 0.2))),
                trust_in_healthcare=max(0, min(1, self.rng.gauss(0.65, 0.2))),
                has_insurance=self.rng.random() < 0.88,
                distance_to_facility_km=max(1, self.rng.expovariate(0.05)),
            )

            # Social network: connect to ~10 random other agents
            self.agents[agent.agent_id] = agent

        # Build social network
        agent_ids = list(self.agents.keys())
        for agent_id in agent_ids:
            n_connections = min(self.rng.randint(3, 15), len(agent_ids) - 1)
            connections = self.rng.sample(
                [a for a in agent_ids if a != agent_id], n_connections
            )
            self.agents[agent_id].social_connections = connections

    def step(self) -> ABMStatistics:
        """Advance simulation by one time step."""
        self.time += self.time_step

        screened = 0
        total_eligible = 0

        for agent in self.agents.values():
            agent.age += self.time_step

            # Natural history progression
            if agent.state == AgentState.HEALTHY:
                annual_incidence = 0.001 * agent.genetic_risk
                if agent.age > 50:
                    annual_incidence *= 2.0
                if agent.family_history:
                    annual_incidence *= 2.0

                if self.rng.random() < annual_incidence * self.time_step:
                    agent.state = AgentState.PRECLINICAL
                    agent.preclinical_onset_age = agent.age
                    agent.tumor_growth_rate = self.rng.gauss(1.5, 0.5)  # mm/year

            elif agent.state == AgentState.PRECLINICAL:
                time_since_onset = agent.age - (agent.preclinical_onset_age or agent.age)
                agent.current_tumor_size_mm = agent.tumor_growth_rate * time_since_onset
                # Clinical detection threshold
                if agent.current_tumor_size_mm > 20:
                    agent.state = AgentState.CLINICAL

            # Social influence
            neighbors = [
                self.agents[nid] for nid in agent.social_connections
                if nid in self.agents
            ]
            agent.social_influence(neighbors)

            # Screening decisions
            if 40 <= agent.age <= 75:
                total_eligible += 1
                if agent.decide_to_screen(self.rng):
                    screened += 1
                    agent.total_screenings += 1
                    agent.last_screening_age = agent.age

                    # Detection
                    if agent.state == AgentState.PRECLINICAL:
                        sensitivity = 0.87
                        if agent.breast_density in ("c", "d"):
                            sensitivity = 0.70
                        if self.rng.random() < sensitivity:
                            agent.state = AgentState.DIAGNOSED
                    elif agent.state == AgentState.HEALTHY:
                        if self.rng.random() < 0.10:
                            agent.false_positives += 1

        stats = ABMStatistics(
            total_agents=len(self.agents),
            screening_rate=screened / total_eligible if total_eligible else 0,
        )
        self.stats_history.append(stats)
        return stats

    def run(self, n_years: int = 30) -> list[ABMStatistics]:
        """Run the simulation for a given number of years."""
        for _ in range(int(n_years / self.time_step)):
            self.step()
        return self.stats_history

    def compute_disparity_metrics(self) -> dict:
        """Analyze screening disparities across demographic groups."""
        by_race: dict[str, list[int]] = {}
        by_insurance: dict[bool, list[int]] = {}

        for agent in self.agents.values():
            by_race.setdefault(agent.race_ethnicity, []).append(agent.total_screenings)
            by_insurance.setdefault(agent.has_insurance, []).append(agent.total_screenings)

        race_means = {r: sum(s) / len(s) for r, s in by_race.items() if s}
        insurance_means = {str(k): sum(s) / len(s) for k, s in by_insurance.items() if s}

        max_rate = max(race_means.values()) if race_means else 0
        min_rate = min(race_means.values()) if race_means else 0

        return {
            "screening_rate_by_race": race_means,
            "screening_rate_by_insurance": insurance_means,
            "max_racial_disparity": max_rate - min_rate,
            "n_agents": len(self.agents),
        }
