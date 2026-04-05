# made by murari ambati
"""
Spatial Transcriptomics Integration for Tumor Microenvironment Analysis.

Integrates spatial gene expression data with imaging to characterize
the tumor microenvironment (TME) at single-cell resolution, informing
screening policy decisions based on molecular tissue architecture.

Novel contribution: First breast cancer screening platform to incorporate
spatial transcriptomics signals into screening decisions — enabling
policies that account for TME heterogeneity, immune infiltration patterns,
and spatial gene expression gradients.

Technologies supported:
    - 10x Visium (55μm resolution, whole transcriptome)
    - MERFISH (100nm resolution, targeted panels)
    - Slide-seq (10μm resolution)
    - Spatial proteomics (CODEX, MIBI)
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

import torch
import torch.nn as nn
import torch.nn.functional as F


# ---------------------------------------------------------------------------
# 1. Spatial Data Types
# ---------------------------------------------------------------------------

class SpatialTechnology(str, Enum):
    VISIUM = "10x_visium"
    MERFISH = "merfish"
    SLIDE_SEQ = "slide_seq"
    CODEX = "codex"
    MIBI = "mibi"


class TMECompartment(str, Enum):
    TUMOR_CORE = "tumor_core"
    TUMOR_MARGIN = "tumor_margin"
    IMMUNE_INFILTRATE = "immune_infiltrate"
    STROMA = "stroma"
    NORMAL_ADJACENT = "normal_adjacent"
    NECROTIC = "necrotic"
    VASCULAR = "vascular"


@dataclass
class SpatialSpot:
    """Single spatial measurement (spot/bead/pixel)."""
    x: float
    y: float
    gene_expression: torch.Tensor  # (n_genes,)
    compartment: TMECompartment | None = None
    cell_type_probs: torch.Tensor | None = None


@dataclass
class SpatialTranscriptomicsResult:
    """Analysis result for spatial transcriptomics data."""
    compartment_map: torch.Tensor           # (H, W) spatial compartment labels
    immune_score: float                     # Overall immune infiltration
    tumor_heterogeneity: float              # Spatial Shannon index
    immune_spatial_pattern: str             # "inflamed", "excluded", "desert"
    gene_signatures: dict[str, float]       # Pathway scores
    risk_modifier: float                    # Adjustment to baseline risk
    spatial_embedding: torch.Tensor         # (embed_dim,) for downstream use


# ---------------------------------------------------------------------------
# 2. Spatial Graph Neural Network
# ---------------------------------------------------------------------------

class SpatialGNN(nn.Module):
    """
    Graph Neural Network over spatial spots/cells.

    Constructs a spatial neighborhood graph where nodes are spots/cells
    and edges connect spatially proximal measurements. Message passing
    captures local tissue architecture patterns.
    """

    def __init__(
        self,
        gene_dim: int = 2000,
        hidden_dim: int = 128,
        n_layers: int = 3,
        k_neighbors: int = 6,
    ) -> None:
        super().__init__()
        self.k_neighbors = k_neighbors

        # Gene expression encoder
        self.gene_encoder = nn.Sequential(
            nn.Linear(gene_dim, 256),
            nn.LayerNorm(256),
            nn.GELU(),
            nn.Linear(256, hidden_dim),
        )

        # Message passing layers
        self.mp_layers = nn.ModuleList()
        for _ in range(n_layers):
            self.mp_layers.append(SpatialMessagePassing(hidden_dim))

        # Spatial attention
        self.spatial_attention = nn.Sequential(
            nn.Linear(2, 32),
            nn.ReLU(),
            nn.Linear(32, 1),
        )

    def _build_knn_graph(
        self,
        coordinates: torch.Tensor,
    ) -> torch.Tensor:
        """Build k-nearest neighbor adjacency from spatial coordinates."""
        # Pairwise distances
        dist = torch.cdist(coordinates, coordinates, p=2)
        # Get k nearest neighbors (excluding self)
        _, indices = dist.topk(self.k_neighbors + 1, largest=False)
        return indices[:, 1:]  # Exclude self

    def forward(
        self,
        gene_expression: torch.Tensor,
        coordinates: torch.Tensor,
    ) -> torch.Tensor:
        """
        Process spatial transcriptomics data via GNN.

        Args:
            gene_expression: (N, gene_dim) expression per spot
            coordinates: (N, 2) spatial coordinates

        Returns:
            Node embeddings (N, hidden_dim)
        """
        # Encode genes
        h = self.gene_encoder(gene_expression)

        # Build spatial graph
        neighbors = self._build_knn_graph(coordinates)

        # Message passing
        for mp_layer in self.mp_layers:
            h = mp_layer(h, neighbors, coordinates)

        return h


class SpatialMessagePassing(nn.Module):
    """Single message passing layer with spatial attention."""

    def __init__(self, hidden_dim: int) -> None:
        super().__init__()

        self.message_net = nn.Sequential(
            nn.Linear(2 * hidden_dim + 2, hidden_dim),
            nn.GELU(),
            nn.Linear(hidden_dim, hidden_dim),
        )

        self.update_net = nn.Sequential(
            nn.Linear(2 * hidden_dim, hidden_dim),
            nn.LayerNorm(hidden_dim),
            nn.GELU(),
        )

        self.attention = nn.Sequential(
            nn.Linear(2 * hidden_dim + 2, 1),
            nn.LeakyReLU(0.2),
        )

    def forward(
        self,
        h: torch.Tensor,        # (N, D)
        neighbors: torch.Tensor,  # (N, K) neighbor indices
        coords: torch.Tensor,    # (N, 2)
    ) -> torch.Tensor:
        N, K = neighbors.shape
        D = h.shape[-1]

        # Gather neighbor features
        h_neighbors = h[neighbors]  # (N, K, D)

        # Spatial offsets
        coord_offsets = coords[neighbors] - coords.unsqueeze(1)  # (N, K, 2)

        # Compute attention weights
        h_expanded = h.unsqueeze(1).expand(-1, K, -1)  # (N, K, D)
        attn_input = torch.cat([h_expanded, h_neighbors, coord_offsets], dim=-1)
        attn_weights = self.attention(attn_input)  # (N, K, 1)
        attn_weights = F.softmax(attn_weights, dim=1)

        # Compute messages
        msg_input = torch.cat([h_expanded, h_neighbors, coord_offsets], dim=-1)
        messages = self.message_net(msg_input)  # (N, K, D)

        # Aggregate with attention
        aggregated = (attn_weights * messages).sum(dim=1)  # (N, D)

        # Update
        updated = self.update_net(torch.cat([h, aggregated], dim=-1))
        return h + updated  # Residual


# ---------------------------------------------------------------------------
# 3. TME Compartment Classifier
# ---------------------------------------------------------------------------

class TMECompartmentClassifier(nn.Module):
    """
    Classify tissue microenvironment compartments from
    spatial gene expression + morphology features.
    """

    def __init__(
        self,
        embed_dim: int = 128,
        n_compartments: int = 7,
    ) -> None:
        super().__init__()
        self.classifier = nn.Sequential(
            nn.Linear(embed_dim, 64),
            nn.GELU(),
            nn.Dropout(0.1),
            nn.Linear(64, n_compartments),
        )

    def forward(self, spot_embeddings: torch.Tensor) -> torch.Tensor:
        """Classify each spot into TME compartment."""
        return self.classifier(spot_embeddings)


# ---------------------------------------------------------------------------
# 4. Immune Spatial Pattern Analyzer
# ---------------------------------------------------------------------------

class ImmuneSpatialAnalyzer(nn.Module):
    """
    Classify immune spatial patterns relevant to breast cancer:
    - Inflamed: immune cells infiltrating tumor
    - Immune-excluded: immune cells at tumor margin only
    - Immune-desert: few immune cells anywhere

    These patterns predict immunotherapy response and prognosis.
    """

    def __init__(self, embed_dim: int = 128) -> None:
        super().__init__()

        # Immune cell type scores
        self.immune_scorer = nn.Sequential(
            nn.Linear(embed_dim, 64),
            nn.ReLU(),
            nn.Linear(64, 8),  # CD8 T, CD4 T, B, NK, M1, M2, Treg, DC
            nn.Sigmoid(),
        )

        # Spatial pattern classifier
        self.pattern_classifier = nn.Sequential(
            nn.Linear(embed_dim + 8, 64),
            nn.ReLU(),
            nn.Linear(64, 3),  # Inflamed, Excluded, Desert
        )

        # Global immune score
        self.immune_score = nn.Sequential(
            nn.Linear(embed_dim, 32),
            nn.ReLU(),
            nn.Linear(32, 1),
            nn.Sigmoid(),
        )

    def forward(
        self,
        spot_embeddings: torch.Tensor,
        compartment_labels: torch.Tensor,
    ) -> dict[str, torch.Tensor]:
        """
        Analyze immune spatial patterns.

        Args:
            spot_embeddings: (N, embed_dim) per-spot embeddings
            compartment_labels: (N,) compartment predictions

        Returns:
            Dict with immune_scores, pattern_logits, global_immune_score
        """
        # Per-spot immune cell scores
        immune_scores = self.immune_scorer(spot_embeddings)

        # Pool by compartment
        pooled = spot_embeddings.mean(dim=0, keepdim=True)

        # Global immune score
        global_score = self.immune_score(pooled)

        # Spatial pattern (needs global context)
        combined = torch.cat([pooled, immune_scores.mean(dim=0, keepdim=True)], dim=-1)
        pattern_logits = self.pattern_classifier(combined)

        return {
            "immune_cell_scores": immune_scores,
            "pattern_logits": pattern_logits,
            "global_immune_score": global_score.squeeze(),
            "pattern_label": ["inflamed", "excluded", "desert"][
                pattern_logits.argmax(dim=-1).item()
            ],
        }


# ---------------------------------------------------------------------------
# 5. Gene Signature Scorer
# ---------------------------------------------------------------------------

class GeneSignatureScorer(nn.Module):
    """
    Score breast cancer-relevant gene signatures from spatial data.

    Key signatures:
    - PAM50 intrinsic subtypes (Luminal A/B, HER2+, Basal, Normal-like)
    - Oncotype DX (21-gene recurrence score)
    - MammaPrint (70-gene prognosis)
    - Immune signatures (TIL, GEP)
    - Proliferation (MKI67, MCM6, etc.)
    """

    # PAM50 gene indices (placeholder — real implementation uses actual gene IDs)
    N_GENES = 2000
    SIGNATURE_SIZES = {
        "pam50": 50,
        "oncotype": 21,
        "mammaprint": 70,
        "immune_geo": 18,
        "proliferation": 11,
        "angiogenesis": 13,
    }

    def __init__(self, gene_dim: int = 2000) -> None:
        super().__init__()

        self.signature_heads = nn.ModuleDict()
        for name, size in self.SIGNATURE_SIZES.items():
            self.signature_heads[name] = nn.Sequential(
                nn.Linear(gene_dim, 64),
                nn.ReLU(),
                nn.Linear(64, 1),
            )

        # Subtype classifier (from PAM50)
        self.subtype_classifier = nn.Sequential(
            nn.Linear(gene_dim, 128),
            nn.ReLU(),
            nn.Linear(128, 5),  # LumA, LumB, HER2, Basal, Normal
        )

    def forward(self, gene_expression: torch.Tensor) -> dict[str, torch.Tensor]:
        """
        Score gene signatures.

        Args:
            gene_expression: (N, gene_dim) expression per spot

        Returns:
            Dict of signature scores
        """
        # Average expression across spots (tissue-level)
        avg_expr = gene_expression.mean(dim=0, keepdim=True)

        scores = {}
        for name, head in self.signature_heads.items():
            scores[name] = head(avg_expr).squeeze()

        scores["subtype_logits"] = self.subtype_classifier(avg_expr).squeeze()

        return scores


# ---------------------------------------------------------------------------
# 6. Complete Spatial Transcriptomics Pipeline
# ---------------------------------------------------------------------------

class SpatialTranscriptomicsPipeline(nn.Module):
    """
    End-to-end pipeline for spatial transcriptomics analysis in
    the ScreenRoute framework.

    Integrates spatial gene expression → GNN → TME compartments →
    immune patterns → gene signatures → risk modification.
    """

    def __init__(
        self,
        gene_dim: int = 2000,
        hidden_dim: int = 128,
        n_gnn_layers: int = 3,
    ) -> None:
        super().__init__()

        self.gnn = SpatialGNN(gene_dim, hidden_dim, n_gnn_layers)
        self.compartment_clf = TMECompartmentClassifier(hidden_dim)
        self.immune_analyzer = ImmuneSpatialAnalyzer(hidden_dim)
        self.signature_scorer = GeneSignatureScorer(gene_dim)

        # Risk modifier based on all spatial features
        self.risk_modifier = nn.Sequential(
            nn.Linear(hidden_dim + 7 + len(GeneSignatureScorer.SIGNATURE_SIZES), 64),
            nn.ReLU(),
            nn.Linear(64, 1),
            nn.Tanh(),  # Risk modifier ∈ [-1, 1]
        )

    def forward(
        self,
        gene_expression: torch.Tensor,
        coordinates: torch.Tensor,
    ) -> SpatialTranscriptomicsResult:
        """
        Full spatial analysis pipeline.

        Args:
            gene_expression: (N, gene_dim) per-spot expression
            coordinates: (N, 2) spatial coordinates
        """
        # Step 1: GNN for spatial context
        spot_embeddings = self.gnn(gene_expression, coordinates)

        # Step 2: Compartment classification
        compartment_logits = self.compartment_clf(spot_embeddings)
        compartment_labels = compartment_logits.argmax(dim=-1)

        # Step 3: Immune analysis
        immune_result = self.immune_analyzer(spot_embeddings, compartment_labels)

        # Step 4: Gene signatures
        signatures = self.signature_scorer(gene_expression)

        # Step 5: Compute risk modifier
        pooled_embedding = spot_embeddings.mean(dim=0)
        compartment_hist = torch.zeros(7, device=gene_expression.device)
        for c in range(7):
            compartment_hist[c] = (compartment_labels == c).float().mean()

        sig_values = torch.stack([v for v in signatures.values() if v.dim() == 0])

        risk_input = torch.cat([
            pooled_embedding, compartment_hist, sig_values
        ]).unsqueeze(0)
        risk_mod = self.risk_modifier(risk_input).item()

        # Spatial heterogeneity (Shannon index over compartments)
        compartment_probs = compartment_hist / (compartment_hist.sum() + 1e-8)
        heterogeneity = -(compartment_probs * torch.log(compartment_probs + 1e-8)).sum().item()

        return SpatialTranscriptomicsResult(
            compartment_map=compartment_labels,
            immune_score=immune_result["global_immune_score"].item(),
            tumor_heterogeneity=heterogeneity,
            immune_spatial_pattern=immune_result["pattern_label"],
            gene_signatures={k: v.item() for k, v in signatures.items() if v.dim() == 0},
            risk_modifier=risk_mod,
            spatial_embedding=pooled_embedding,
        )
