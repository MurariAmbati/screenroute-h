# made by murari ambati
"""Attention visualization for Transformer-based screening models."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import numpy as np


@dataclass
class AttentionHead:
    layer: int
    head: int
    weights: np.ndarray  # shape: (seq_len, seq_len)
    feature_names: list[str]


@dataclass
class AttentionVisualization:
    heads: list[AttentionHead]
    input_tokens: list[str]
    aggregated_attention: np.ndarray
    most_attended_pairs: list[tuple[str, str, float]]
    clinical_interpretation: str


class AttentionVisualizer:
    """Visualize and interpret attention patterns in temporal screening models."""

    def __init__(self, feature_names: list[str]):
        self.feature_names = feature_names

    def extract_attention(
        self, attention_weights: list[np.ndarray], token_names: list[str] | None = None
    ) -> AttentionVisualization:
        """
        Extract and aggregate attention from multi-head attention layers.

        Args:
            attention_weights: List of attention matrices, one per layer.
                Each shape: (n_heads, seq_len, seq_len)
            token_names: Optional names for each position in sequence.
        """
        tokens = token_names or [f"t{i}" for i in range(attention_weights[0].shape[-1])]
        heads: list[AttentionHead] = []

        for layer_idx, layer_attn in enumerate(attention_weights):
            n_heads = layer_attn.shape[0]
            for head_idx in range(n_heads):
                heads.append(
                    AttentionHead(
                        layer=layer_idx,
                        head=head_idx,
                        weights=layer_attn[head_idx],
                        feature_names=tokens,
                    )
                )

        # Aggregate across all heads and layers (mean)
        all_weights = np.stack([h.weights for h in heads])
        aggregated = all_weights.mean(axis=0)

        # Find most attended pairs
        seq_len = aggregated.shape[0]
        pairs: list[tuple[str, str, float]] = []
        for i in range(seq_len):
            for j in range(seq_len):
                if i != j:
                    pairs.append((tokens[i], tokens[j], float(aggregated[i, j])))
        pairs.sort(key=lambda x: x[2], reverse=True)

        interpretation = self._interpret_attention(aggregated, tokens, pairs[:5])

        return AttentionVisualization(
            heads=heads,
            input_tokens=tokens,
            aggregated_attention=aggregated,
            most_attended_pairs=pairs[:10],
            clinical_interpretation=interpretation,
        )

    def compute_rollout(
        self, attention_weights: list[np.ndarray]
    ) -> np.ndarray:
        """Attention rollout across layers."""
        result = np.eye(attention_weights[0].shape[-1])
        for layer_attn in attention_weights:
            # Average across heads
            attn = layer_attn.mean(axis=0)
            # Add identity (residual connection)
            attn = 0.5 * attn + 0.5 * np.eye(attn.shape[0])
            # Row-normalize
            attn = attn / attn.sum(axis=-1, keepdims=True)
            result = result @ attn
        return result

    def feature_importance_from_attention(
        self, attention_weights: list[np.ndarray], feature_names: list[str]
    ) -> list[tuple[str, float]]:
        """Derive feature importance scores from attention weights."""
        rollout = self.compute_rollout(attention_weights)
        # Use last token's attention distribution
        last_token_attn = rollout[-1]
        # Normalize
        importance = last_token_attn / last_token_attn.sum()

        result = list(zip(feature_names[:len(importance)], importance.tolist()))
        result.sort(key=lambda x: x[1], reverse=True)
        return result

    def _interpret_attention(
        self,
        aggregated: np.ndarray,
        tokens: list[str],
        top_pairs: list[tuple[str, str, float]],
    ) -> str:
        parts = ["Attention pattern analysis:"]
        col_sums = aggregated.sum(axis=0)
        most_attended_idx = int(np.argmax(col_sums))
        parts.append(
            f"Most attended position: {tokens[most_attended_idx]} "
            f"(total incoming attention: {col_sums[most_attended_idx]:.3f})"
        )

        if top_pairs:
            parts.append("Top attention connections:")
            for src, tgt, weight in top_pairs[:3]:
                parts.append(f"  {src} -> {tgt}: {weight:.3f}")

        row_entropy = -np.sum(
            aggregated * np.log(aggregated + 1e-10), axis=1
        )
        mean_entropy = float(row_entropy.mean())
        parts.append(
            f"Mean attention entropy: {mean_entropy:.3f} "
            f"({'diffuse' if mean_entropy > 2.0 else 'focused'} attention pattern)"
        )

        return "\n".join(parts)


@dataclass
class IntegratedGradientsResult:
    attributions: np.ndarray
    feature_names: list[str]
    convergence_delta: float
    baseline: np.ndarray
    input_values: np.ndarray

    def top_features(self, k: int = 10) -> list[tuple[str, float]]:
        abs_attr = np.abs(self.attributions)
        top_indices = np.argsort(abs_attr)[::-1][:k]
        return [
            (self.feature_names[i], float(self.attributions[i]))
            for i in top_indices
        ]


class IntegratedGradientsExplainer:
    """Integrated Gradients for attribution in differentiable models."""

    def __init__(
        self,
        forward_fn: Any,
        feature_names: list[str],
        n_steps: int = 50,
    ):
        self.forward_fn = forward_fn
        self.feature_names = feature_names
        self.n_steps = n_steps

    def explain(
        self, instance: np.ndarray, baseline: np.ndarray | None = None
    ) -> IntegratedGradientsResult:
        if baseline is None:
            baseline = np.zeros_like(instance)

        alphas = np.linspace(0, 1, self.n_steps + 1)
        interpolated = np.array(
            [baseline + alpha * (instance - baseline) for alpha in alphas]
        )

        # Numerical gradient approximation
        gradients = np.zeros_like(interpolated)
        eps = 1e-5
        for i in range(interpolated.shape[1]):
            perturbed_plus = interpolated.copy()
            perturbed_minus = interpolated.copy()
            perturbed_plus[:, i] += eps
            perturbed_minus[:, i] -= eps

            preds_plus = np.array(
                [self.forward_fn(p.reshape(1, -1))[0] for p in perturbed_plus]
            )
            preds_minus = np.array(
                [self.forward_fn(p.reshape(1, -1))[0] for p in perturbed_minus]
            )
            gradients[:, i] = (preds_plus - preds_minus) / (2 * eps)

        avg_gradients = gradients[:-1].mean(axis=0) + gradients[1:].mean(axis=0)
        avg_gradients /= 2
        attributions = (instance - baseline) * avg_gradients

        # Convergence check
        pred_diff = (
            self.forward_fn(instance.reshape(1, -1))[0]
            - self.forward_fn(baseline.reshape(1, -1))[0]
        )
        convergence_delta = float(abs(attributions.sum() - pred_diff))

        return IntegratedGradientsResult(
            attributions=attributions,
            feature_names=self.feature_names,
            convergence_delta=convergence_delta,
            baseline=baseline,
            input_values=instance,
        )
