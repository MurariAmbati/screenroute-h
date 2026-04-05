# made by murari ambati
"""Active Learning for intelligent sample selection and annotation.

Selects the most informative samples for expert radiologist annotation,
maximizing model improvement per annotation dollar spent.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable

import numpy as np


class AcquisitionStrategy(str, Enum):
    UNCERTAINTY = "uncertainty"
    ENTROPY = "entropy"
    MARGIN = "margin"
    BALD = "bald"  # Bayesian Active Learning by Disagreement
    CORE_SET = "core_set"
    BADGE = "badge"  # Batch Active learning by Diverse Gradient Embeddings
    EXPECTED_IMPROVEMENT = "expected_improvement"
    CLINICAL_PRIORITY = "clinical_priority"


@dataclass
class AnnotationRequest:
    sample_id: str
    acquisition_score: float
    strategy: AcquisitionStrategy
    predicted_risk: float
    uncertainty: float
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class ActiveLearningState:
    total_budget: int
    spent_budget: int
    labeled_pool_size: int
    unlabeled_pool_size: int
    current_model_auc: float
    rounds_completed: int
    history: list[dict[str, Any]] = field(default_factory=list)


class UncertaintySampler:
    """Select samples where the model is most uncertain."""

    def __init__(self, n_forward_passes: int = 20, seed: int = 42):
        self.n_forward_passes = n_forward_passes
        self.rng = np.random.default_rng(seed)

    def score(
        self,
        predictions: np.ndarray,
        strategy: AcquisitionStrategy = AcquisitionStrategy.ENTROPY,
    ) -> np.ndarray:
        if strategy == AcquisitionStrategy.ENTROPY:
            eps = 1e-10
            return -(predictions * np.log(predictions + eps) + (1 - predictions) * np.log(1 - predictions + eps))

        elif strategy == AcquisitionStrategy.MARGIN:
            return 1.0 - np.abs(2 * predictions - 1)

        elif strategy == AcquisitionStrategy.UNCERTAINTY:
            return np.minimum(predictions, 1 - predictions)

        return np.zeros(len(predictions))

    def score_bald(
        self, mc_predictions: np.ndarray  # shape: (n_passes, n_samples)
    ) -> np.ndarray:
        """BALD: mutual information between predictions and model parameters."""
        mean_preds = mc_predictions.mean(axis=0)
        eps = 1e-10

        # Predictive entropy
        H_pred = -(mean_preds * np.log(mean_preds + eps) + (1 - mean_preds) * np.log(1 - mean_preds + eps))

        # Expected entropy
        entropies = -(
            mc_predictions * np.log(mc_predictions + eps)
            + (1 - mc_predictions) * np.log(1 - mc_predictions + eps)
        )
        E_H = entropies.mean(axis=0)

        # Mutual information = H[y|x] - E_theta[H[y|x, theta]]
        return H_pred - E_H


class CoreSetSampler:
    """Greedy core-set selection for diverse batch sampling."""

    def __init__(self, seed: int = 42):
        self.rng = np.random.default_rng(seed)

    def select(
        self,
        embeddings: np.ndarray,  # (n_unlabeled, dim)
        labeled_embeddings: np.ndarray,  # (n_labeled, dim)
        batch_size: int,
    ) -> np.ndarray:
        """Select batch_size points that maximize min-distance to labeled set."""
        if len(labeled_embeddings) == 0:
            indices = self.rng.choice(len(embeddings), batch_size, replace=False)
            return indices

        selected: list[int] = []
        remaining = set(range(len(embeddings)))

        # Distances from each unlabeled point to nearest labeled point
        all_labeled = labeled_embeddings
        for _ in range(batch_size):
            if not remaining:
                break

            remaining_list = list(remaining)
            remaining_emb = embeddings[remaining_list]

            dists = np.linalg.norm(
                remaining_emb[:, None, :] - all_labeled[None, :, :], axis=2
            )
            min_dists = dists.min(axis=1)

            # Select point with maximum minimum distance (farthest from labeled)
            best_idx = remaining_list[int(np.argmax(min_dists))]
            selected.append(best_idx)
            remaining.discard(best_idx)

            # Update labeled set
            all_labeled = np.vstack([all_labeled, embeddings[best_idx : best_idx + 1]])

        return np.array(selected)


class ClinicalPrioritySampler:
    """Prioritize annotation based on clinical significance.

    Gives higher priority to cases where annotation would have
    the most clinical impact (e.g., borderline risk, dense breasts,
    high-risk demographics underrepresented in training data).
    """

    def __init__(self):
        self.demographic_weights: dict[str, float] = {
            "black": 1.5,
            "hispanic": 1.3,
            "asian": 1.2,
            "ai_an": 1.8,
            "white": 1.0,
        }
        self.clinical_factors: dict[str, float] = {
            "dense_breasts": 1.4,
            "family_history": 1.3,
            "brca_carrier": 1.6,
            "young_age": 1.2,
        }

    def score(
        self,
        uncertainty_scores: np.ndarray,
        demographics: list[str],
        clinical_flags: list[set[str]],
    ) -> np.ndarray:
        priority = uncertainty_scores.copy()

        for i, (demo, flags) in enumerate(zip(demographics, clinical_flags)):
            demo_weight = self.demographic_weights.get(demo, 1.0)
            clin_weight = max(
                (self.clinical_factors.get(f, 1.0) for f in flags),
                default=1.0,
            )
            priority[i] *= demo_weight * clin_weight

        return priority


class ActiveLearningPipeline:
    """End-to-end active learning pipeline for screening model improvement."""

    def __init__(
        self,
        strategy: AcquisitionStrategy = AcquisitionStrategy.BALD,
        batch_size: int = 50,
        budget: int = 1000,
        seed: int = 42,
    ):
        self.strategy = strategy
        self.batch_size = batch_size
        self.state = ActiveLearningState(
            total_budget=budget,
            spent_budget=0,
            labeled_pool_size=0,
            unlabeled_pool_size=0,
            current_model_auc=0.0,
            rounds_completed=0,
        )
        self.uncertainty_sampler = UncertaintySampler(seed=seed)
        self.coreset_sampler = CoreSetSampler(seed=seed)
        self.clinical_sampler = ClinicalPrioritySampler()

    def select_batch(
        self,
        predictions: np.ndarray,
        embeddings: np.ndarray | None = None,
        labeled_embeddings: np.ndarray | None = None,
        mc_predictions: np.ndarray | None = None,
        demographics: list[str] | None = None,
        clinical_flags: list[set[str]] | None = None,
    ) -> list[int]:
        """Select next batch of samples for annotation."""
        remaining = min(
            self.batch_size,
            self.state.total_budget - self.state.spent_budget,
            len(predictions),
        )
        if remaining <= 0:
            return []

        if self.strategy == AcquisitionStrategy.BALD and mc_predictions is not None:
            scores = self.uncertainty_sampler.score_bald(mc_predictions)
        elif self.strategy == AcquisitionStrategy.CORE_SET and embeddings is not None and labeled_embeddings is not None:
            indices = self.coreset_sampler.select(
                embeddings, labeled_embeddings, remaining
            )
            return indices.tolist()
        elif self.strategy == AcquisitionStrategy.CLINICAL_PRIORITY:
            uncertainty = self.uncertainty_sampler.score(predictions)
            scores = self.clinical_sampler.score(
                uncertainty,
                demographics or ["white"] * len(predictions),
                clinical_flags or [set()] * len(predictions),
            )
        else:
            scores = self.uncertainty_sampler.score(predictions, self.strategy)

        top_indices = np.argsort(scores)[::-1][:remaining]

        self.state.spent_budget += len(top_indices)
        self.state.rounds_completed += 1
        self.state.history.append({
            "round": self.state.rounds_completed,
            "batch_size": len(top_indices),
            "mean_score": float(scores[top_indices].mean()),
            "strategy": self.strategy.value,
        })

        return top_indices.tolist()

    def create_annotation_requests(
        self,
        selected_indices: list[int],
        sample_ids: list[str],
        predictions: np.ndarray,
        uncertainties: np.ndarray,
    ) -> list[AnnotationRequest]:
        return [
            AnnotationRequest(
                sample_id=sample_ids[idx],
                acquisition_score=float(uncertainties[idx]),
                strategy=self.strategy,
                predicted_risk=float(predictions[idx]),
                uncertainty=float(uncertainties[idx]),
            )
            for idx in selected_indices
        ]
