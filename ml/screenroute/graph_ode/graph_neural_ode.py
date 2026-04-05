# made by murari ambati
"""
ScreenRoute — Graph Neural ODE for Disease Dynamics
=====================================================

Combines Graph Neural Networks with Neural ODEs to model the continuous-time
evolution of patient disease states on a population interaction graph.

Key Innovation: Instead of modelling patients independently, we model them
as nodes in a dynamic graph where edges represent shared risk factors,
genetic similarity, or geographic proximity.  The GNN-ODE learns a
*continuous-time message-passing* dynamics that captures how disease risk
evolves and propagates through patient subpopulations.

Applications:
  • Population-level risk trajectory forecasting
  • Epidemic/cluster detection in screening registries
  • Optimal intervention timing on the population graph
"""

from __future__ import annotations

import math
from typing import Dict, List, Optional, Tuple

import torch
import torch.nn as nn
import torch.nn.functional as F


# ---------------------------------------------------------------------------
# Graph Representation
# ---------------------------------------------------------------------------

class PatientGraph:
    """Sparse patient interaction graph."""

    def __init__(
        self,
        node_features: torch.Tensor,  # [N, D]
        edge_index: torch.Tensor,      # [2, E]
        edge_attr: Optional[torch.Tensor] = None,  # [E, D_e]
    ) -> None:
        self.x = node_features
        self.edge_index = edge_index
        self.edge_attr = edge_attr
        self.num_nodes = node_features.shape[0]
        self.num_edges = edge_index.shape[1]

    @staticmethod
    def build_knn_graph(
        features: torch.Tensor,
        k: int = 10,
    ) -> "PatientGraph":
        """Build k-NN graph from patient feature matrix."""
        N = features.shape[0]
        # Pairwise distances
        dist = torch.cdist(features, features)
        _, indices = dist.topk(k + 1, largest=False)  # +1 for self
        indices = indices[:, 1:]  # remove self-loops

        src = torch.arange(N).unsqueeze(1).expand(-1, k).reshape(-1)
        dst = indices.reshape(-1)
        edge_index = torch.stack([src, dst], dim=0)

        # Edge weight = inverse distance
        edge_dist = dist[src, dst]
        edge_attr = (1.0 / (edge_dist + 1e-6)).unsqueeze(-1)

        return PatientGraph(features, edge_index, edge_attr)


# ---------------------------------------------------------------------------
# GNN Layer (Message Passing)
# ---------------------------------------------------------------------------

class GNNLayer(nn.Module):
    """Single message-passing layer with edge-conditioned messages."""

    def __init__(self, node_dim: int, edge_dim: int = 1, hidden_dim: int = 64) -> None:
        super().__init__()
        self.message_net = nn.Sequential(
            nn.Linear(2 * node_dim + edge_dim, hidden_dim),
            nn.GELU(),
            nn.Linear(hidden_dim, node_dim),
        )
        self.update_net = nn.Sequential(
            nn.Linear(2 * node_dim, hidden_dim),
            nn.GELU(),
            nn.Linear(hidden_dim, node_dim),
        )
        self.norm = nn.LayerNorm(node_dim)

    def forward(
        self,
        x: torch.Tensor,          # [N, D]
        edge_index: torch.Tensor,  # [2, E]
        edge_attr: Optional[torch.Tensor] = None,
    ) -> torch.Tensor:
        src, dst = edge_index[0], edge_index[1]
        N, D = x.shape

        # Construct messages
        x_src = x[src]  # [E, D]
        x_dst = x[dst]  # [E, D]

        if edge_attr is not None:
            msg_input = torch.cat([x_src, x_dst, edge_attr], dim=-1)
        else:
            msg_input = torch.cat([x_src, x_dst, torch.ones(len(src), 1, device=x.device)], dim=-1)

        messages = self.message_net(msg_input)  # [E, D]

        # Aggregate messages (mean pooling)
        agg = torch.zeros(N, D, device=x.device)
        count = torch.zeros(N, 1, device=x.device)
        agg.scatter_add_(0, dst.unsqueeze(-1).expand_as(messages), messages)
        count.scatter_add_(0, dst.unsqueeze(-1), torch.ones_like(dst.unsqueeze(-1).float()))
        agg = agg / (count + 1e-8)

        # Update
        updated = self.update_net(torch.cat([x, agg], dim=-1))
        return self.norm(x + updated)


# ---------------------------------------------------------------------------
# Neural ODE Function (with GNN dynamics)
# ---------------------------------------------------------------------------

class GNNODEFunction(nn.Module):
    """
    dx/dt = f_θ(x, t, G)

    The dynamics function uses GNN message passing so that each node's
    temporal derivative depends on its neighbours in the patient graph.
    """

    def __init__(
        self,
        node_dim: int,
        edge_dim: int = 1,
        n_gnn_layers: int = 2,
        time_embed_dim: int = 16,
    ) -> None:
        super().__init__()
        self.time_embed = nn.Sequential(
            nn.Linear(1, time_embed_dim),
            nn.GELU(),
            nn.Linear(time_embed_dim, node_dim),
        )
        self.gnn_layers = nn.ModuleList([
            GNNLayer(node_dim, edge_dim) for _ in range(n_gnn_layers)
        ])
        self.out = nn.Sequential(
            nn.Linear(node_dim, node_dim),
            nn.Tanh(),  # bounded derivative for stability
        )
        self._edge_index: Optional[torch.Tensor] = None
        self._edge_attr: Optional[torch.Tensor] = None

    def set_graph(self, edge_index: torch.Tensor, edge_attr: Optional[torch.Tensor] = None) -> None:
        self._edge_index = edge_index
        self._edge_attr = edge_attr

    def forward(self, t: torch.Tensor, x: torch.Tensor) -> torch.Tensor:
        """Compute dx/dt at time t."""
        # Time conditioning
        t_emb = self.time_embed(t.reshape(1, 1).expand(x.shape[0], 1))
        h = x + t_emb

        # GNN message passing
        if self._edge_index is not None:
            for layer in self.gnn_layers:
                h = layer(h, self._edge_index, self._edge_attr)

        return self.out(h)


# ---------------------------------------------------------------------------
# Euler ODE Solver (no external dependency)
# ---------------------------------------------------------------------------

class ODESolver:
    """Adaptive-step Runge-Kutta 4 solver for Neural ODEs."""

    @staticmethod
    def solve(
        func: nn.Module,
        x0: torch.Tensor,
        t_span: torch.Tensor,
        method: str = "rk4",
    ) -> torch.Tensor:
        """
        Solve ODE from t_span[0] to t_span[-1], returning states at all t.
        Returns: [len(t_span), *x0.shape]
        """
        solutions = [x0]
        x = x0

        for i in range(len(t_span) - 1):
            t0 = t_span[i]
            t1 = t_span[i + 1]
            dt = t1 - t0

            if method == "euler":
                x = x + dt * func(t0, x)
            elif method == "rk4":
                k1 = func(t0, x)
                k2 = func(t0 + dt / 2, x + dt / 2 * k1)
                k3 = func(t0 + dt / 2, x + dt / 2 * k2)
                k4 = func(t1, x + dt * k3)
                x = x + (dt / 6) * (k1 + 2 * k2 + 2 * k3 + k4)
            else:
                # Midpoint method
                k1 = func(t0, x)
                k2 = func(t0 + dt / 2, x + dt / 2 * k1)
                x = x + dt * k2

            solutions.append(x)

        return torch.stack(solutions)  # [T, N, D]


# ---------------------------------------------------------------------------
# Full Graph Neural ODE Model
# ---------------------------------------------------------------------------

class GraphNeuralODE(nn.Module):
    """
    Graph Neural ODE for continuous-time disease dynamics on a patient graph.

    Given initial patient states x(0) and a population graph G, predicts
    the continuous trajectory x(t) for each patient.  The dynamics are
    governed by learned GNN message-passing, meaning each patient's risk
    trajectory is influenced by similar patients' trajectories.

    This is unprecedented in screening: no existing system models
    population-level screening dynamics as a continuous GNN-ODE.
    """

    def __init__(
        self,
        input_dim: int = 32,
        hidden_dim: int = 64,
        output_dim: int = 4,  # risk states
        edge_dim: int = 1,
        n_gnn_layers: int = 2,
    ) -> None:
        super().__init__()
        self.encoder = nn.Sequential(
            nn.Linear(input_dim, hidden_dim),
            nn.LayerNorm(hidden_dim),
            nn.GELU(),
        )

        self.ode_func = GNNODEFunction(
            hidden_dim, edge_dim, n_gnn_layers,
        )

        self.decoder = nn.Sequential(
            nn.Linear(hidden_dim, hidden_dim),
            nn.GELU(),
            nn.Linear(hidden_dim, output_dim),
        )

        self.hidden_dim = hidden_dim

    def forward(
        self,
        graph: PatientGraph,
        t_eval: torch.Tensor,  # [T] — time points to evaluate
    ) -> torch.Tensor:
        """
        Forward pass: encode → integrate ODE → decode at each time point.
        Returns: [T, N, output_dim]
        """
        # Encode initial states
        h0 = self.encoder(graph.x)  # [N, hidden_dim]

        # Set graph structure in ODE function
        self.ode_func.set_graph(
            graph.edge_index,
            graph.edge_attr,
        )

        # Integrate ODE
        trajectory = ODESolver.solve(
            self.ode_func, h0, t_eval, method="rk4"
        )  # [T, N, hidden_dim]

        # Decode to observable risk states
        T, N, D = trajectory.shape
        decoded = self.decoder(trajectory.reshape(T * N, D))
        return decoded.reshape(T, N, -1)

    def predict_risk_trajectory(
        self,
        graph: PatientGraph,
        horizon_years: float = 10.0,
        n_steps: int = 20,
    ) -> Dict[str, torch.Tensor]:
        """Predict risk trajectories for all patients over a time horizon."""
        t_eval = torch.linspace(0, horizon_years, n_steps)

        self.eval()
        with torch.no_grad():
            trajectories = self.forward(graph, t_eval)

        # Risk probabilities via softmax at each time step
        risk_probs = F.softmax(trajectories, dim=-1)

        return {
            "time_points": t_eval,
            "raw_trajectories": trajectories,
            "risk_probabilities": risk_probs,
            "mean_population_risk": risk_probs.mean(dim=1),
        }


# ---------------------------------------------------------------------------
# Intervention Optimizer on the Graph
# ---------------------------------------------------------------------------

class GraphInterventionOptimizer:
    """
    Finds optimal nodes (patients) to intervene on to maximally reduce
    population-level risk, accounting for graph diffusion effects.

    Uses influence maximisation on the GNN-ODE trajectory.
    """

    def __init__(
        self,
        model: GraphNeuralODE,
        budget: int = 50,
    ) -> None:
        self.model = model
        self.budget = budget

    def greedy_influence_maximisation(
        self,
        graph: PatientGraph,
        t_eval: torch.Tensor,
        intervention_effect: float = -0.5,
    ) -> Dict[str, Any]:
        """
        Greedy selection of patients to screen/intervene, maximising
        population-level risk reduction through graph diffusion.
        """
        selected: List[int] = []
        baseline = self.model.predict_risk_trajectory(graph, n_steps=len(t_eval))
        baseline_risk = baseline["risk_probabilities"][:, :, -1].mean()  # highest risk class

        total_reduction = 0.0

        for _ in range(self.budget):
            best_node = -1
            best_reduction = 0.0

            for node_id in range(graph.num_nodes):
                if node_id in selected:
                    continue

                # Simulate intervening on this node
                modified_x = graph.x.clone()
                modified_x[node_id] += intervention_effect
                modified_graph = PatientGraph(modified_x, graph.edge_index, graph.edge_attr)

                result = self.model.predict_risk_trajectory(
                    modified_graph, n_steps=len(t_eval)
                )
                new_risk = result["risk_probabilities"][:, :, -1].mean()
                reduction = (baseline_risk - new_risk).item()

                if reduction > best_reduction:
                    best_reduction = reduction
                    best_node = node_id

            if best_node >= 0:
                selected.append(best_node)
                total_reduction += best_reduction

        return {
            "selected_patients": selected,
            "total_risk_reduction": total_reduction,
            "per_patient_impact": total_reduction / max(len(selected), 1),
        }
