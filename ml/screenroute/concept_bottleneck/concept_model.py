# made by murari ambati
"""
ScreenRoute — Concept Bottleneck Model for Interpretable Screening
====================================================================

Implements a Concept Bottleneck Model (CBM) where the network first
predicts human-interpretable clinical concepts, then uses ONLY those
concepts to make the final screening decision.

This provides:
  • Full interpretability: every prediction is explained by its concept values
  • Concept intervention: clinicians can override predicted concepts
  • Concept completeness analysis: which concepts are sufficient
  • Sequential concept acquisition: ask for concepts one at a time

Reference: Koh et al. "Concept Bottleneck Models" (ICML 2020)
Extended with concept intervention, sequential testing, and
concept discovery.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

import torch
import torch.nn as nn
import torch.nn.functional as F


# ---------------------------------------------------------------------------
# Clinical Concept Definitions
# ---------------------------------------------------------------------------

@dataclass
class ClinicalConcept:
    name: str
    description: str
    concept_type: str  # "binary", "continuous", "ordinal"
    interpretable_range: Optional[Tuple[float, float]] = None
    clinical_meaning: str = ""


SCREENING_CONCEPTS: List[ClinicalConcept] = [
    ClinicalConcept("mass_present", "Presence of a mass lesion", "binary",
                    clinical_meaning="Whether a distinct mass is visible"),
    ClinicalConcept("mass_shape", "Shape regularity of mass", "continuous", (0, 1),
                    clinical_meaning="0=round/regular, 1=irregular/spiculated"),
    ClinicalConcept("mass_margin", "Margin definition", "continuous", (0, 1),
                    clinical_meaning="0=well-defined, 1=ill-defined/spiculated"),
    ClinicalConcept("calcification_present", "Presence of calcifications", "binary",
                    clinical_meaning="Whether calcifications are detected"),
    ClinicalConcept("calcification_morphology", "Calcification shape concern", "continuous", (0, 1),
                    clinical_meaning="0=benign-appearing, 1=pleomorphic/fine-linear"),
    ClinicalConcept("calcification_distribution", "Calcification spatial pattern", "continuous", (0, 1),
                    clinical_meaning="0=diffuse/regional, 1=clustered/segmental"),
    ClinicalConcept("architectural_distortion", "Presence of architectural distortion", "binary",
                    clinical_meaning="Parenchymal distortion without visible mass"),
    ClinicalConcept("asymmetry", "Breast tissue asymmetry level", "continuous", (0, 1),
                    clinical_meaning="0=symmetric, 1=developing/focal asymmetry"),
    ClinicalConcept("skin_thickening", "Skin thickening present", "binary",
                    clinical_meaning="Abnormal skin thickening on imaging"),
    ClinicalConcept("lymph_node_abnormal", "Axillary lymph node abnormality", "binary",
                    clinical_meaning="Abnormal-appearing axillary nodes"),
    ClinicalConcept("breast_density", "Parenchymal density level", "continuous", (0, 1),
                    clinical_meaning="0=fatty, 1=extremely dense"),
    ClinicalConcept("prior_finding_change", "Change from prior examination", "continuous", (-1, 1),
                    clinical_meaning="-1=decreased, 0=stable, 1=increased"),
    ClinicalConcept("tissue_heterogeneity", "Parenchymal texture heterogeneity", "continuous", (0, 1),
                    clinical_meaning="Texture uniformity of breast tissue"),
    ClinicalConcept("vascular_prominence", "Vascular pattern prominence", "continuous", (0, 1),
                    clinical_meaning="Degree of vascular marking visibility"),
    ClinicalConcept("perilesional_edema", "Surrounding tissue edema", "binary",
                    clinical_meaning="Edema around a lesion"),
]


# ---------------------------------------------------------------------------
# Concept Predictor (X → Concepts)
# ---------------------------------------------------------------------------

class ConceptPredictor(nn.Module):
    """Predicts clinical concepts from raw features (or imaging embeddings)."""

    def __init__(
        self,
        input_dim: int = 512,
        n_concepts: int = 15,
        hidden_dim: int = 256,
    ) -> None:
        super().__init__()
        self.shared = nn.Sequential(
            nn.Linear(input_dim, hidden_dim),
            nn.BatchNorm1d(hidden_dim),
            nn.GELU(),
            nn.Dropout(0.2),
            nn.Linear(hidden_dim, hidden_dim),
            nn.BatchNorm1d(hidden_dim),
            nn.GELU(),
        )

        # Independent head per concept for modularity
        self.concept_heads = nn.ModuleList([
            nn.Sequential(
                nn.Linear(hidden_dim, 64),
                nn.GELU(),
                nn.Linear(64, 1),
            )
            for _ in range(n_concepts)
        ])

        self.n_concepts = n_concepts

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """Returns concept predictions [B, n_concepts]."""
        h = self.shared(x)
        concepts = [head(h) for head in self.concept_heads]
        return torch.cat(concepts, dim=-1)  # [B, n_concepts]


# ---------------------------------------------------------------------------
# Label Predictor (Concepts → Decision)
# ---------------------------------------------------------------------------

class LabelPredictor(nn.Module):
    """Predicts screening decision from concepts ONLY — the bottleneck."""

    def __init__(
        self,
        n_concepts: int = 15,
        n_classes: int = 6,  # BI-RADS 0-5
        hidden_dim: int = 64,
    ) -> None:
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(n_concepts, hidden_dim),
            nn.GELU(),
            nn.Linear(hidden_dim, hidden_dim),
            nn.GELU(),
            nn.Linear(hidden_dim, n_classes),
        )

    def forward(self, concepts: torch.Tensor) -> torch.Tensor:
        return self.net(concepts)


# ---------------------------------------------------------------------------
# Concept Bottleneck Model
# ---------------------------------------------------------------------------

class ConceptBottleneckModel(nn.Module):
    """
    Full Concept Bottleneck Model:
      X → ConceptPredictor → concepts → LabelPredictor → decision

    Key properties:
      1. Every prediction is explained by its intermediate concept values
      2. Clinicians can *intervene* on concepts (override predicted values)
      3. The model is independently auditable at concept and decision level
    """

    def __init__(
        self,
        input_dim: int = 512,
        n_concepts: int = 15,
        n_classes: int = 6,
        hidden_dim: int = 256,
        concept_loss_weight: float = 5.0,
    ) -> None:
        super().__init__()
        self.concept_predictor = ConceptPredictor(input_dim, n_concepts, hidden_dim)
        self.label_predictor = LabelPredictor(n_concepts, n_classes)
        self.concept_loss_weight = concept_loss_weight
        self.n_concepts = n_concepts
        self.concept_defs = SCREENING_CONCEPTS[:n_concepts]

    def forward(
        self,
        x: torch.Tensor,
        concept_interventions: Optional[Dict[int, float]] = None,
    ) -> Dict[str, torch.Tensor]:
        """
        Forward pass with optional concept interventions.

        Args:
            x: input features [B, input_dim]
            concept_interventions: {concept_idx: value} to override
        """
        # Predict concepts
        predicted_concepts = self.concept_predictor(x)  # [B, n_concepts]

        # Apply sigmoid for binary concepts, identity for continuous
        concept_probs = torch.sigmoid(predicted_concepts)

        # Apply interventions if provided
        if concept_interventions:
            concept_probs = concept_probs.clone()
            for idx, value in concept_interventions.items():
                concept_probs[:, idx] = value

        # Predict label from concepts only
        logits = self.label_predictor(concept_probs)

        return {
            "logits": logits,
            "concepts": concept_probs,
            "raw_concepts": predicted_concepts,
        }

    def compute_loss(
        self,
        x: torch.Tensor,
        concept_labels: torch.Tensor,
        task_labels: torch.Tensor,
    ) -> Dict[str, torch.Tensor]:
        """Joint loss: concept prediction + task prediction."""
        out = self.forward(x)

        # Task loss
        task_loss = F.cross_entropy(out["logits"], task_labels)

        # Concept loss — binary concepts use BCE, continuous use MSE
        concept_loss = torch.tensor(0.0, device=x.device)
        for i, cdef in enumerate(self.concept_defs):
            if cdef.concept_type == "binary":
                concept_loss += F.binary_cross_entropy_with_logits(
                    out["raw_concepts"][:, i], concept_labels[:, i]
                )
            else:
                concept_loss += F.mse_loss(out["concepts"][:, i], concept_labels[:, i])

        concept_loss /= self.n_concepts
        total = task_loss + self.concept_loss_weight * concept_loss

        return {
            "total_loss": total,
            "task_loss": task_loss,
            "concept_loss": concept_loss,
        }


# ---------------------------------------------------------------------------
# Concept Intervention Engine
# ---------------------------------------------------------------------------

class ConceptInterventionEngine:
    """
    Enables clinicians to override model-predicted concepts and
    observe how the final decision changes — full counterfactual
    control over the interpretable bottleneck.
    """

    def __init__(self, model: ConceptBottleneckModel) -> None:
        self.model = model

    def predict_with_intervention(
        self,
        x: torch.Tensor,
        interventions: Dict[str, float],
    ) -> Dict[str, any]:
        """
        Predict with named concept interventions.

        Args:
            interventions: {"mass_present": 0.0, "breast_density": 0.8}
        """
        # Map concept names to indices
        name_to_idx = {c.name: i for i, c in enumerate(self.model.concept_defs)}
        idx_interventions = {}
        for name, value in interventions.items():
            if name in name_to_idx:
                idx_interventions[name_to_idx[name]] = value

        self.model.eval()
        with torch.no_grad():
            # Without intervention
            out_original = self.model(x)
            # With intervention
            out_intervened = self.model(x, concept_interventions=idx_interventions)

        original_pred = out_original["logits"].argmax(dim=-1)
        intervened_pred = out_intervened["logits"].argmax(dim=-1)

        changes = {}
        for name, value in interventions.items():
            idx = name_to_idx.get(name)
            if idx is not None:
                original_val = out_original["concepts"][0, idx].item()
                changes[name] = {
                    "original": round(original_val, 3),
                    "intervened": value,
                    "delta": round(value - original_val, 3),
                }

        return {
            "original_prediction": original_pred.item(),
            "intervened_prediction": intervened_pred.item(),
            "prediction_changed": (original_pred != intervened_pred).any().item(),
            "original_concepts": out_original["concepts"][0].tolist(),
            "intervened_concepts": out_intervened["concepts"][0].tolist(),
            "concept_changes": changes,
        }


# ---------------------------------------------------------------------------
# Sequential Concept Acquisition
# ---------------------------------------------------------------------------

class SequentialConceptAcquisition:
    """
    Determines which concept to acquire next to maximally reduce
    uncertainty about the final prediction — optimal test ordering
    applied to concept queries.
    """

    def __init__(self, model: ConceptBottleneckModel) -> None:
        self.model = model

    def information_gain(
        self,
        x: torch.Tensor,
        known_concepts: Dict[int, float],
        candidate_idx: int,
        n_samples: int = 20,
    ) -> float:
        """Expected information gain from observing a concept."""
        self.model.eval()

        # Current prediction entropy
        with torch.no_grad():
            out_current = self.model(x, concept_interventions=known_concepts)
            current_probs = F.softmax(out_current["logits"], dim=-1)
            current_entropy = -(current_probs * (current_probs + 1e-10).log()).sum(dim=-1)

        # Expected entropy after observing concept
        expected_entropy = 0.0
        concept_pred = out_current["concepts"][0, candidate_idx].item()

        # Sample possible concept values (using predicted distribution)
        for val in np.linspace(0, 1, n_samples):
            # Intervention with this value
            new_interventions = {**known_concepts, candidate_idx: val}
            with torch.no_grad():
                out_hyp = self.model(x, concept_interventions=new_interventions)
                hyp_probs = F.softmax(out_hyp["logits"], dim=-1)
                hyp_entropy = -(hyp_probs * (hyp_probs + 1e-10).log()).sum(dim=-1)

            # Weight by likelihood of this concept value
            # Simple Gaussian likelihood around predicted value
            likelihood = math.exp(-0.5 * ((val - concept_pred) / 0.3) ** 2)
            expected_entropy += likelihood * hyp_entropy.item()

        expected_entropy /= n_samples
        return current_entropy.item() - expected_entropy

    def recommend_next_concept(
        self,
        x: torch.Tensor,
        known_concepts: Dict[int, float],
    ) -> List[Tuple[int, str, float]]:
        """Rank unknown concepts by expected information gain."""
        import numpy as np

        unknown = [
            i for i in range(self.model.n_concepts)
            if i not in known_concepts
        ]

        gains = []
        for idx in unknown:
            ig = self.information_gain(x, known_concepts, idx)
            name = self.model.concept_defs[idx].name if idx < len(self.model.concept_defs) else f"concept_{idx}"
            gains.append((idx, name, ig))

        gains.sort(key=lambda t: t[2], reverse=True)
        return gains


# ---------------------------------------------------------------------------
# Concept Completeness Analysis
# ---------------------------------------------------------------------------

class ConceptCompletenessAnalyzer:
    """
    Measures how complete the concept set is for the prediction task.
    A complete concept set means the concepts contain all information
    needed for the task — leakage through the bottleneck is zero.
    """

    def __init__(self, model: ConceptBottleneckModel) -> None:
        self.model = model

    def compute_completeness(
        self,
        x: torch.Tensor,
        concept_labels: torch.Tensor,
        task_labels: torch.Tensor,
    ) -> Dict[str, float]:
        """
        Completeness score: how much task-relevant information flows
        through the concept bottleneck vs. being lost.
        """
        self.model.eval()
        with torch.no_grad():
            # Full model accuracy (concept bottleneck)
            out_cbm = self.model(x)
            cbm_acc = (out_cbm["logits"].argmax(-1) == task_labels).float().mean()

            # Oracle concepts → label predictor
            oracle_logits = self.model.label_predictor(concept_labels)
            oracle_acc = (oracle_logits.argmax(-1) == task_labels).float().mean()

        return {
            "cbm_accuracy": cbm_acc.item(),
            "oracle_concept_accuracy": oracle_acc.item(),
            "completeness_score": min(cbm_acc.item() / (oracle_acc.item() + 1e-6), 1.0),
            "information_gap": max(0.0, oracle_acc.item() - cbm_acc.item()),
        }

    def per_concept_importance(
        self,
        x: torch.Tensor,
        task_labels: torch.Tensor,
    ) -> List[Tuple[str, float]]:
        """Ablation-based concept importance — drop each concept."""
        self.model.eval()
        with torch.no_grad():
            out_full = self.model(x)
            base_acc = (out_full["logits"].argmax(-1) == task_labels).float().mean().item()

        importances = []
        for i in range(self.model.n_concepts):
            with torch.no_grad():
                # Zero out concept i
                interventions = {i: 0.0}
                out_ablated = self.model(x, concept_interventions=interventions)
                abl_acc = (out_ablated["logits"].argmax(-1) == task_labels).float().mean().item()

            drop = base_acc - abl_acc
            name = self.model.concept_defs[i].name if i < len(self.model.concept_defs) else f"concept_{i}"
            importances.append((name, drop))

        importances.sort(key=lambda t: t[1], reverse=True)
        return importances


# Need numpy for SequentialConceptAcquisition
import numpy as np
