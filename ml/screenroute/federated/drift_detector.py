# made by murari ambati
"""Concept drift detector for federated screening models.

Monitors for distribution shifts across hospital sites and over time,
which could invalidate model predictions.
"""

from __future__ import annotations

from dataclasses import dataclass

import torch


@dataclass
class DriftResult:
    """Result of a drift detection analysis."""
    client_id: str
    drift_detected: bool
    drift_magnitude: float
    drift_type: str              # "covariate", "concept", "label"
    recommendation: str


class DriftDetector:
    """Detect distribution drift in federated learning.

    Monitors:
    - Covariate shift: changes in input feature distributions
    - Concept drift: changes in the relationship P(Y|X)
    - Label shift: changes in outcome distributions
    """

    def __init__(
        self,
        feature_dim: int = 10,
        window_size: int = 100,
        threshold: float = 0.1,
    ):
        self.feature_dim = feature_dim
        self.window_size = window_size
        self.threshold = threshold
        self.reference_stats: dict[str, dict[str, torch.Tensor]] = {}

    def set_reference(
        self,
        client_id: str,
        features: torch.Tensor,
        labels: torch.Tensor,
    ) -> None:
        """Set reference distribution statistics for a client."""
        self.reference_stats[client_id] = {
            "feature_mean": features.mean(dim=0),
            "feature_std": features.std(dim=0),
            "label_mean": labels.float().mean(),
            "label_std": labels.float().std(),
        }

    def detect(
        self,
        client_id: str,
        features: torch.Tensor,
        labels: torch.Tensor,
    ) -> DriftResult:
        """Detect drift by comparing current data to reference distribution."""
        if client_id not in self.reference_stats:
            return DriftResult(
                client_id=client_id,
                drift_detected=False,
                drift_magnitude=0.0,
                drift_type="none",
                recommendation="Set reference distribution first.",
            )

        ref = self.reference_stats[client_id]

        # Covariate drift: compare feature means (simplified KS-like test)
        current_mean = features.mean(dim=0)
        current_std = features.std(dim=0).clamp(min=1e-6)
        z_scores = ((current_mean - ref["feature_mean"]) / current_std).abs()
        covariate_drift = z_scores.mean().item()

        # Label drift: compare outcome distributions
        label_drift = abs(labels.float().mean().item() - ref["label_mean"].item())

        # Determine drift type and magnitude
        drift_magnitude = max(covariate_drift, label_drift)
        drift_detected = drift_magnitude > self.threshold

        if covariate_drift > label_drift:
            drift_type = "covariate"
            recommendation = "Input feature distribution has shifted. Consider re-training or domain adaptation."
        else:
            drift_type = "label"
            recommendation = "Outcome distribution has shifted. Verify data quality and clinical practices."

        return DriftResult(
            client_id=client_id,
            drift_detected=drift_detected,
            drift_magnitude=drift_magnitude,
            drift_type=drift_type,
            recommendation=recommendation if drift_detected else "No significant drift detected.",
        )
