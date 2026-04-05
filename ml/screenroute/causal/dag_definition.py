# made by murari ambati
"""Causal DAG definition for breast cancer screening.

Defines the directed acyclic graph encoding causal relationships between
risk factors, screening decisions, and outcomes.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class CausalNode:
    """A node in the causal DAG."""
    name: str
    description: str
    node_type: str  # "exposure", "confounder", "mediator", "outcome", "instrument"
    observable: bool = True


@dataclass
class CausalEdge:
    """A directed edge in the causal DAG."""
    source: str
    target: str
    edge_type: str = "causal"  # "causal", "confounding", "selection"
    strength: float | None = None


class ScreeningCausalDAG:
    """Causal DAG for breast cancer screening decisions.

    Encodes the causal structure:
    - Risk factors → Cancer development
    - Screening decisions → Detection (mediator)
    - Cancer + Detection → Outcomes (mortality, stage at diagnosis)
    - Confounders: SES, access, density
    """

    def __init__(self) -> None:
        self.nodes: dict[str, CausalNode] = {}
        self.edges: list[CausalEdge] = []
        self._build_default_dag()

    def _build_default_dag(self) -> None:
        """Construct the default screening causal DAG."""
        # Nodes
        node_defs = [
            CausalNode("age", "Patient age", "confounder"),
            CausalNode("family_history", "Family history of breast cancer", "exposure"),
            CausalNode("genetics", "BRCA1/2 and polygenic risk", "exposure"),
            CausalNode("breast_density", "Mammographic breast density", "confounder"),
            CausalNode("hormonal_exposure", "HRT, parity, menarche age", "exposure"),
            CausalNode("bmi", "Body mass index", "confounder"),
            CausalNode("race_ethnicity", "Race/ethnicity", "confounder"),
            CausalNode("ses", "Socioeconomic status", "confounder"),
            CausalNode("screening_access", "Geographic/insurance access", "confounder"),
            CausalNode("screening_decision", "Screening modality + interval", "exposure"),
            CausalNode("cancer_presence", "True cancer presence/absence", "mediator", observable=False),
            CausalNode("cancer_stage", "Stage at diagnosis", "mediator"),
            CausalNode("detection", "Cancer detected by screening", "mediator"),
            CausalNode("false_positive", "False positive result", "outcome"),
            CausalNode("overdiagnosis", "Overdiagnosis of indolent cancer", "outcome"),
            CausalNode("mortality", "Breast cancer mortality", "outcome"),
            CausalNode("quality_of_life", "Quality-adjusted life years", "outcome"),
            CausalNode("radiation_exposure", "Cumulative radiation dose", "outcome"),
        ]
        for node in node_defs:
            self.nodes[node.name] = node

        # Edges
        edge_defs = [
            # Risk factors → Cancer
            ("age", "cancer_presence"), ("family_history", "cancer_presence"),
            ("genetics", "cancer_presence"), ("hormonal_exposure", "cancer_presence"),
            ("bmi", "cancer_presence"), ("breast_density", "cancer_presence"),
            # Risk factors → Screening decision (confounding)
            ("age", "screening_decision"), ("family_history", "screening_decision"),
            ("breast_density", "screening_decision"), ("ses", "screening_access"),
            ("screening_access", "screening_decision"),
            ("race_ethnicity", "screening_access"),
            # Screening → Detection
            ("screening_decision", "detection"), ("screening_decision", "radiation_exposure"),
            ("cancer_presence", "detection"),
            ("breast_density", "detection"),  # Density affects sensitivity
            # Detection → Outcomes
            ("detection", "cancer_stage"), ("cancer_stage", "mortality"),
            ("cancer_presence", "mortality"),
            ("detection", "false_positive"), ("detection", "overdiagnosis"),
            ("cancer_stage", "quality_of_life"), ("mortality", "quality_of_life"),
            ("false_positive", "quality_of_life"),
            ("overdiagnosis", "quality_of_life"),
        ]
        for src, tgt in edge_defs:
            self.edges.append(CausalEdge(source=src, target=tgt))

    def get_parents(self, node: str) -> list[str]:
        return [e.source for e in self.edges if e.target == node]

    def get_children(self, node: str) -> list[str]:
        return [e.target for e in self.edges if e.source == node]

    def get_confounders(self, treatment: str, outcome: str) -> list[str]:
        """Find common causes (confounders) of treatment and outcome."""
        treatment_parents = set(self.get_parents(treatment))
        outcome_ancestors = self._get_ancestors(outcome)
        return list(treatment_parents & outcome_ancestors)

    def _get_ancestors(self, node: str) -> set[str]:
        ancestors = set()
        frontier = self.get_parents(node)
        while frontier:
            current = frontier.pop()
            if current not in ancestors:
                ancestors.add(current)
                frontier.extend(self.get_parents(current))
        return ancestors

    def to_adjacency_dict(self) -> dict[str, list[str]]:
        adj: dict[str, list[str]] = {n: [] for n in self.nodes}
        for e in self.edges:
            adj[e.source].append(e.target)
        return adj

    def to_networkx(self):
        """Convert to NetworkX DiGraph for analysis."""
        import networkx as nx
        G = nx.DiGraph()
        for name, node in self.nodes.items():
            G.add_node(name, **{"description": node.description, "type": node.node_type})
        for edge in self.edges:
            G.add_edge(edge.source, edge.target, type=edge.edge_type)
        return G
