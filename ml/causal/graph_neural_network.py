# made by murari ambati
"""
Graph Neural Network for causal DAG reasoning.

Uses message-passing neural networks over the causal DAG structure
to learn node representations that capture both direct and indirect
causal effects on breast cancer risk.
"""

from __future__ import annotations

from typing import Any

import torch
import torch.nn as nn
import torch.nn.functional as F


class GraphAttentionLayer(nn.Module):
    """Single GAT layer with multi-head attention."""

    def __init__(
        self,
        in_features: int,
        out_features: int,
        n_heads: int = 4,
        dropout: float = 0.1,
        concat: bool = True,
    ):
        super().__init__()
        self.n_heads = n_heads
        self.out_features = out_features
        self.concat = concat

        self.W = nn.Linear(in_features, out_features * n_heads, bias=False)
        self.a_src = nn.Parameter(torch.randn(n_heads, out_features))
        self.a_tgt = nn.Parameter(torch.randn(n_heads, out_features))
        self.dropout = nn.Dropout(dropout)
        self.leaky_relu = nn.LeakyReLU(0.2)

    def forward(
        self,
        x: torch.Tensor,           # (N, in_features)
        adj: torch.Tensor,          # (N, N) adjacency matrix
    ) -> torch.Tensor:
        N = x.size(0)
        h = self.W(x).view(N, self.n_heads, self.out_features)

        # Attention coefficients
        e_src = (h * self.a_src).sum(dim=-1)  # (N, heads)
        e_tgt = (h * self.a_tgt).sum(dim=-1)  # (N, heads)

        # Pairwise attention: e_ij = LeakyReLU(e_src_i + e_tgt_j)
        attn = self.leaky_relu(
            e_src.unsqueeze(1) + e_tgt.unsqueeze(0)  # (N, N, heads)
        )

        # Mask non-edges
        mask = adj.unsqueeze(-1).expand_as(attn)
        attn = attn.masked_fill(mask == 0, float("-inf"))
        attn = F.softmax(attn, dim=1)
        attn = self.dropout(attn)

        # Aggregate: h'_i = || concat heads: σ(Σ_j α_ij h_j)
        out = torch.einsum("ijh,jhd->ihd", attn, h)

        if self.concat:
            return out.reshape(N, self.n_heads * self.out_features)
        return out.mean(dim=1)


class CausalGraphNetwork(nn.Module):
    """
    Multi-layer GAT over the breast cancer causal DAG.
    
    Nodes represent risk factors (age, density, family history, genetics,
    hormonal factors, etc.). Edges encode causal relationships.
    Learns representations that capture both direct and mediated effects.
    """

    CAUSAL_NODES = [
        "age", "menarche_age", "menopause_age", "parity", "age_first_birth",
        "bmi", "breast_density", "family_history", "brca1", "brca2",
        "prior_biopsy", "atypical_hyperplasia", "hrt_use", "alcohol",
        "physical_activity", "radiation_exposure", "lobular_carcinoma_in_situ",
        "race_ethnicity", "socioeconomic_status", "mammography_access",
    ]

    def __init__(
        self,
        n_nodes: int = 20,
        node_feature_dim: int = 16,
        hidden_dim: int = 64,
        output_dim: int = 32,
        n_layers: int = 3,
        n_heads: int = 4,
        dropout: float = 0.1,
    ):
        super().__init__()
        self.node_embedding = nn.Linear(node_feature_dim, hidden_dim)

        self.gat_layers = nn.ModuleList()
        for i in range(n_layers):
            in_dim = hidden_dim * n_heads if i > 0 else hidden_dim
            concat = i < n_layers - 1
            self.gat_layers.append(
                GraphAttentionLayer(
                    in_dim, hidden_dim, n_heads, dropout,
                    concat=concat,
                )
            )

        final_dim = hidden_dim * n_heads if n_layers == 1 else hidden_dim
        self.readout = nn.Sequential(
            nn.Linear(final_dim, output_dim),
            nn.ReLU(),
            nn.Linear(output_dim, output_dim),
        )

        self.risk_head = nn.Linear(output_dim, 1)
        self.effect_head = nn.Linear(output_dim, n_nodes)

    def forward(
        self,
        node_features: torch.Tensor,   # (batch, n_nodes, feature_dim)
        adj: torch.Tensor,              # (batch, n_nodes, n_nodes)
    ) -> dict[str, torch.Tensor]:
        batch_size, n_nodes, _ = node_features.shape
        results = {"node_embeddings": [], "risk_scores": [], "causal_effects": []}

        for b in range(batch_size):
            x = self.node_embedding(node_features[b])
            for layer in self.gat_layers:
                x = F.elu(layer(x, adj[b]))

            graph_repr = x.mean(dim=0)
            node_repr = self.readout(x)

            results["node_embeddings"].append(node_repr)
            results["risk_scores"].append(self.risk_head(graph_repr))
            results["causal_effects"].append(self.effect_head(graph_repr))

        return {
            "node_embeddings": torch.stack(results["node_embeddings"]),
            "risk_scores": torch.stack(results["risk_scores"]),
            "causal_effects": torch.stack(results["causal_effects"]),
        }


class InterventionalPredictor(nn.Module):
    """
    Predict effects of interventions on risk using the causal DAG.
    
    Given an intervention do(X=x), propagates effects through the
    graph structure to predict the change in risk.
    """

    def __init__(self, causal_gnn: CausalGraphNetwork, n_nodes: int = 20):
        super().__init__()
        self.gnn = causal_gnn
        self.intervention_encoder = nn.Sequential(
            nn.Linear(n_nodes * 2, 64),
            nn.ReLU(),
            nn.Linear(64, 32),
            nn.ReLU(),
            nn.Linear(32, 1),
        )

    def forward(
        self,
        node_features: torch.Tensor,
        adj: torch.Tensor,
        intervention_mask: torch.Tensor,  # (batch, n_nodes) binary
        intervention_values: torch.Tensor,  # (batch, n_nodes) new values
    ) -> dict[str, torch.Tensor]:
        # Factual prediction
        factual = self.gnn(node_features, adj)

        # Apply do-calculus: remove incoming edges for intervened nodes
        adj_intervened = adj.clone()
        for b in range(adj.size(0)):
            intervened = intervention_mask[b].bool()
            adj_intervened[b, :, intervened] = 0
            adj_intervened[b, intervened, intervened] = 1

        # Replace features for intervened nodes
        features_intervened = node_features.clone()
        features_intervened[intervention_mask.bool()] = intervention_values[intervention_mask.bool()]

        counterfactual = self.gnn(features_intervened, adj_intervened)

        return {
            "factual_risk": factual["risk_scores"],
            "counterfactual_risk": counterfactual["risk_scores"],
            "risk_reduction": factual["risk_scores"] - counterfactual["risk_scores"],
            "factual_effects": factual["causal_effects"],
            "counterfactual_effects": counterfactual["causal_effects"],
        }
