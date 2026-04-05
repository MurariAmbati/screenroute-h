# made by murari ambati
"""Explainability (XAI) module for breast cancer screening risk models."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable

import numpy as np


class ExplanationType(str, Enum):
    SHAP = "shap"
    LIME = "lime"
    ATTENTION = "attention"
    COUNTERFACTUAL = "counterfactual"
    FEATURE_IMPORTANCE = "feature_importance"
    ANCHORS = "anchors"
    INTEGRATED_GRADIENTS = "integrated_gradients"
    PROTOTYPE = "prototype"


@dataclass
class FeatureAttribution:
    feature_name: str
    attribution_value: float
    baseline_value: float
    actual_value: float
    direction: str  # "increases_risk" or "decreases_risk"

    @property
    def impact_magnitude(self) -> str:
        abs_val = abs(self.attribution_value)
        if abs_val > 0.15:
            return "high"
        elif abs_val > 0.05:
            return "moderate"
        return "low"


@dataclass
class Explanation:
    explanation_type: ExplanationType
    prediction: float
    confidence: float
    attributions: list[FeatureAttribution] = field(default_factory=list)
    narrative: str = ""
    counterfactuals: list[dict[str, Any]] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)


class KernelSHAPExplainer:
    """SHAP-based explanations for risk predictions."""

    def __init__(
        self,
        predict_fn: Callable[[np.ndarray], np.ndarray],
        feature_names: list[str],
        n_samples: int = 1000,
        seed: int = 42,
    ):
        self.predict_fn = predict_fn
        self.feature_names = feature_names
        self.n_samples = n_samples
        self.rng = np.random.default_rng(seed)
        self.background_data: np.ndarray | None = None

    def set_background(self, data: np.ndarray) -> None:
        if len(data) <= 100:
            self.background_data = data
        else:
            indices = self.rng.choice(len(data), 100, replace=False)
            self.background_data = data[indices]

    def explain(self, instance: np.ndarray) -> Explanation:
        if self.background_data is None:
            raise RuntimeError("Background data must be set before explaining")

        n_features = len(instance)
        shap_values = np.zeros(n_features)

        for _ in range(self.n_samples):
            perm = self.rng.permutation(n_features)
            bg_idx = self.rng.integers(0, len(self.background_data))
            bg = self.background_data[bg_idx].copy()

            x_with = bg.copy()
            x_without = bg.copy()

            for feat_idx in perm:
                x_with[feat_idx] = instance[feat_idx]
                pred_with = self.predict_fn(x_with.reshape(1, -1))[0]
                pred_without = self.predict_fn(x_without.reshape(1, -1))[0]
                shap_values[feat_idx] += (pred_with - pred_without) / self.n_samples
                x_without[feat_idx] = instance[feat_idx]

        prediction = float(self.predict_fn(instance.reshape(1, -1))[0])
        bg_mean_vals = self.background_data.mean(axis=0)

        attributions = []
        for i, (name, sv) in enumerate(zip(self.feature_names, shap_values)):
            attributions.append(
                FeatureAttribution(
                    feature_name=name,
                    attribution_value=float(sv),
                    baseline_value=float(bg_mean_vals[i]),
                    actual_value=float(instance[i]),
                    direction="increases_risk" if sv > 0 else "decreases_risk",
                )
            )

        attributions.sort(key=lambda a: abs(a.attribution_value), reverse=True)
        narrative = self._generate_narrative(prediction, attributions[:5])

        return Explanation(
            explanation_type=ExplanationType.SHAP,
            prediction=prediction,
            confidence=0.85,
            attributions=attributions,
            narrative=narrative,
        )

    def _generate_narrative(
        self, prediction: float, top_features: list[FeatureAttribution]
    ) -> str:
        risk_level = "high" if prediction > 0.2 else "moderate" if prediction > 0.1 else "low"
        parts = [
            f"The predicted 5-year breast cancer risk is {prediction:.1%}, classified as {risk_level} risk."
        ]

        increasing = [f for f in top_features if f.direction == "increases_risk"]
        decreasing = [f for f in top_features if f.direction == "decreases_risk"]

        if increasing:
            names = [f.feature_name.replace("_", " ") for f in increasing[:3]]
            parts.append(
                f"The primary risk-increasing factors are: {', '.join(names)}."
            )

        if decreasing:
            names = [f.feature_name.replace("_", " ") for f in decreasing[:2]]
            parts.append(
                f"Risk-protective factors include: {', '.join(names)}."
            )

        return " ".join(parts)


class LIMEExplainer:
    """Local Interpretable Model-agnostic Explanations."""

    def __init__(
        self,
        predict_fn: Callable[[np.ndarray], np.ndarray],
        feature_names: list[str],
        n_samples: int = 500,
        seed: int = 42,
    ):
        self.predict_fn = predict_fn
        self.feature_names = feature_names
        self.n_samples = n_samples
        self.rng = np.random.default_rng(seed)

    def explain(self, instance: np.ndarray, sigma: float = 0.1) -> Explanation:
        n_features = len(instance)
        perturbations = self.rng.normal(0, sigma, (self.n_samples, n_features))
        perturbed = instance + perturbations

        predictions = self.predict_fn(perturbed)
        distances = np.linalg.norm(perturbations, axis=1)
        kernel_weights = np.exp(-distances**2 / (2 * sigma**2))

        # Weighted linear regression
        W = np.diag(kernel_weights)
        X = perturbations
        y = predictions
        try:
            coeffs = np.linalg.solve(X.T @ W @ X + 1e-6 * np.eye(n_features), X.T @ W @ y)
        except np.linalg.LinAlgError:
            coeffs = np.zeros(n_features)

        prediction = float(self.predict_fn(instance.reshape(1, -1))[0])

        attributions = []
        for i, (name, coeff) in enumerate(zip(self.feature_names, coeffs)):
            attributions.append(
                FeatureAttribution(
                    feature_name=name,
                    attribution_value=float(coeff),
                    baseline_value=0.0,
                    actual_value=float(instance[i]),
                    direction="increases_risk" if coeff > 0 else "decreases_risk",
                )
            )

        attributions.sort(key=lambda a: abs(a.attribution_value), reverse=True)

        return Explanation(
            explanation_type=ExplanationType.LIME,
            prediction=prediction,
            confidence=0.80,
            attributions=attributions,
            narrative=self._generate_narrative(prediction, attributions[:5]),
        )

    def _generate_narrative(
        self, prediction: float, top_features: list[FeatureAttribution]
    ) -> str:
        parts = [f"LIME local explanation for risk prediction of {prediction:.1%}."]
        for feat in top_features[:3]:
            impact = "increases" if feat.direction == "increases_risk" else "decreases"
            parts.append(
                f"{feat.feature_name.replace('_', ' ')} ({feat.actual_value:.2f}) {impact} risk by ~{abs(feat.attribution_value):.3f}."
            )
        return " ".join(parts)


class CounterfactualExplainer:
    """Counterfactual explanations: what minimal changes would alter the prediction."""

    def __init__(
        self,
        predict_fn: Callable[[np.ndarray], np.ndarray],
        feature_names: list[str],
        feature_ranges: dict[str, tuple[float, float]] | None = None,
        immutable_features: list[str] | None = None,
    ):
        self.predict_fn = predict_fn
        self.feature_names = feature_names
        self.feature_ranges = feature_ranges or {}
        self.immutable = set(immutable_features or [])

    def find_counterfactual(
        self,
        instance: np.ndarray,
        target_class: int = 0,
        max_iter: int = 200,
        step_size: float = 0.01,
    ) -> Explanation:
        current = instance.copy().astype(float)
        prediction = float(self.predict_fn(instance.reshape(1, -1))[0])
        original_class = 1 if prediction > 0.5 else 0

        if original_class == target_class:
            return Explanation(
                explanation_type=ExplanationType.COUNTERFACTUAL,
                prediction=prediction,
                confidence=1.0,
                narrative="Already in the target class; no counterfactual needed.",
            )

        best_cf: np.ndarray | None = None
        best_distance = float("inf")

        for _ in range(max_iter):
            pred = self.predict_fn(current.reshape(1, -1))[0]
            cf_class = 1 if pred > 0.5 else 0
            if cf_class == target_class:
                dist = float(np.linalg.norm(current - instance))
                if dist < best_distance:
                    best_distance = dist
                    best_cf = current.copy()
                break

            grad_approx = np.zeros_like(current)
            for i in range(len(current)):
                if self.feature_names[i] in self.immutable:
                    continue
                perturbed = current.copy()
                perturbed[i] += 0.01
                grad_approx[i] = (
                    self.predict_fn(perturbed.reshape(1, -1))[0] - pred
                ) / 0.01

            direction = -1 if target_class == 0 else 1
            current += direction * step_size * grad_approx

            for i, name in enumerate(self.feature_names):
                if name in self.feature_ranges:
                    lo, hi = self.feature_ranges[name]
                    current[i] = np.clip(current[i], lo, hi)

        counterfactuals = []
        if best_cf is not None:
            changes = {}
            for i, name in enumerate(self.feature_names):
                if abs(best_cf[i] - instance[i]) > 1e-6:
                    changes[name] = {
                        "from": float(instance[i]),
                        "to": float(best_cf[i]),
                        "change": float(best_cf[i] - instance[i]),
                    }
            counterfactuals.append(changes)

        cf_pred = float(self.predict_fn(best_cf.reshape(1, -1))[0]) if best_cf is not None else prediction

        return Explanation(
            explanation_type=ExplanationType.COUNTERFACTUAL,
            prediction=prediction,
            confidence=0.75,
            counterfactuals=counterfactuals,
            narrative=self._generate_narrative(prediction, cf_pred, counterfactuals),
        )

    def _generate_narrative(
        self,
        original_pred: float,
        cf_pred: float,
        counterfactuals: list[dict[str, Any]],
    ) -> str:
        if not counterfactuals:
            return "No counterfactual found with minimal changes."

        changes = counterfactuals[0]
        parts = [
            f"To change the prediction from {original_pred:.1%} to {cf_pred:.1%}, "
            f"the following minimal changes would be needed:"
        ]
        for name, vals in changes.items():
            parts.append(
                f"  - {name.replace('_', ' ')}: "
                f"{vals['from']:.2f} -> {vals['to']:.2f}"
            )
        return "\n".join(parts)


@dataclass
class ModelCard:
    """ML model documentation card following Google Model Cards framework."""

    model_name: str
    version: str
    model_type: str
    description: str
    intended_use: str
    out_of_scope_use: str
    training_data: str
    evaluation_data: str
    metrics: dict[str, float] = field(default_factory=dict)
    fairness_metrics: dict[str, dict[str, float]] = field(default_factory=dict)
    limitations: list[str] = field(default_factory=list)
    ethical_considerations: list[str] = field(default_factory=list)
    caveats: list[str] = field(default_factory=list)

    def to_markdown(self) -> str:
        lines = [
            f"# Model Card: {self.model_name} (v{self.version})",
            "",
            f"**Type:** {self.model_type}",
            "",
            "## Description",
            self.description,
            "",
            "## Intended Use",
            self.intended_use,
            "",
            "## Out of Scope Use",
            self.out_of_scope_use,
            "",
            "## Training Data",
            self.training_data,
            "",
            "## Evaluation Data",
            self.evaluation_data,
            "",
            "## Performance Metrics",
        ]
        for k, v in self.metrics.items():
            lines.append(f"- **{k}:** {v:.4f}")

        if self.fairness_metrics:
            lines.extend(["", "## Fairness Metrics"])
            for group, metrics in self.fairness_metrics.items():
                lines.append(f"### {group}")
                for k, v in metrics.items():
                    lines.append(f"- {k}: {v:.4f}")

        if self.limitations:
            lines.extend(["", "## Limitations"])
            for lim in self.limitations:
                lines.append(f"- {lim}")

        if self.ethical_considerations:
            lines.extend(["", "## Ethical Considerations"])
            for ec in self.ethical_considerations:
                lines.append(f"- {ec}")

        return "\n".join(lines)
