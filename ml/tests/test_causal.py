# made by murari ambati
"""Tests for causal inference module."""

import pytest
import torch
import numpy as np

from screenroute.causal.dag_definition import ScreeningCausalDAG
from screenroute.causal.do_calculus import DoCalculusEngine
from screenroute.causal.sensitivity import RosenbaumSensitivity


class TestCausalDAG:
    def test_nodes_and_edges(self):
        dag = ScreeningCausalDAG()
        assert len(dag.nodes) == 18
        assert len(dag.edges) == 22

    def test_parents(self):
        dag = ScreeningCausalDAG()
        parents = dag.parents("breast_cancer")
        assert len(parents) > 0

    def test_to_networkx(self):
        dag = ScreeningCausalDAG()
        G = dag.to_networkx()
        assert len(G.nodes) == 18
        assert len(G.edges) == 22


class TestDoCalculus:
    def test_backdoor_adjustment(self):
        dag = ScreeningCausalDAG()
        engine = DoCalculusEngine(dag)
        adjustment = engine.identify_adjustment_set(
            treatment="screening_interval",
            outcome="breast_cancer",
        )
        assert isinstance(adjustment, set)

    def test_mutilated_graph(self):
        dag = ScreeningCausalDAG()
        engine = DoCalculusEngine(dag)
        mutilated = engine.do_intervention(
            "screening_interval",
            dag.edges,
        )
        # Intervention removes edges INTO treatment
        assert len(mutilated) <= len(dag.edges)


class TestSensitivity:
    def test_gamma_range(self):
        np.random.seed(42)
        treated_outcomes = np.random.rand(50)
        control_outcomes = np.random.rand(50)
        sensitivity = RosenbaumSensitivity()
        results = sensitivity.analyze(
            treated_outcomes=treated_outcomes,
            control_outcomes=control_outcomes,
            gamma_range=(1.0, 3.0),
        )
        assert "gammas" in results
        assert "p_values" in results
