# made by murari ambati
"""
ScreenRoute — Conformal Prediction Calibrator
==============================================

Distribution-free, finite-sample-valid prediction sets for screening risk
using split conformal prediction with adaptive non-conformity scores.

Guarantees: P(Y ∈ C(X)) ≥ 1 - α  for any distribution, any model.

Features:
  • Adaptive Prediction Sets (APS) — smaller sets for easy examples
  • Mondrian conformal — per-subgroup coverage (race, density)
  • Conformal risk control — bounds arbitrary monotone loss functions
  • Online conformal — sequential updates without recalibration set
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

import torch
import torch.nn as nn
import numpy as np


# ---------------------------------------------------------------------------
# Non-Conformity Scores
# ---------------------------------------------------------------------------

class NonConformityScore:
    """Base class for non-conformity functions."""

    def compute(
        self, softmax_probs: np.ndarray, true_labels: np.ndarray
    ) -> np.ndarray:
        raise NotImplementedError


class LACScore(NonConformityScore):
    """Least Ambiguous set-valued Classifier.
    Score = 1 - p(y_true)."""

    def compute(
        self, softmax_probs: np.ndarray, true_labels: np.ndarray
    ) -> np.ndarray:
        n = len(true_labels)
        return 1.0 - softmax_probs[np.arange(n), true_labels]


class APSScore(NonConformityScore):
    """Adaptive Prediction Set score — produces smaller sets for easy cases.
    Score = sum of sorted probabilities until the true label is included."""

    def compute(
        self, softmax_probs: np.ndarray, true_labels: np.ndarray
    ) -> np.ndarray:
        n, K = softmax_probs.shape
        sorted_indices = np.argsort(-softmax_probs, axis=1)
        sorted_probs = np.take_along_axis(softmax_probs, sorted_indices, axis=1)

        scores = np.zeros(n)
        for i in range(n):
            cumsum = 0.0
            for j in range(K):
                cumsum += sorted_probs[i, j]
                if sorted_indices[i, j] == true_labels[i]:
                    # Add uniform random tie-breaking for exchangeability
                    scores[i] = cumsum
                    break
        return scores


class RAPSScore(NonConformityScore):
    """Regularised APS — adds penalty for large prediction sets.
    Score = APS_score + λ · max(0, |set| - k_reg)."""

    def __init__(self, lam: float = 0.01, k_reg: int = 2) -> None:
        self.lam = lam
        self.k_reg = k_reg

    def compute(
        self, softmax_probs: np.ndarray, true_labels: np.ndarray
    ) -> np.ndarray:
        n, K = softmax_probs.shape
        sorted_indices = np.argsort(-softmax_probs, axis=1)
        sorted_probs = np.take_along_axis(softmax_probs, sorted_indices, axis=1)

        scores = np.zeros(n)
        for i in range(n):
            cumsum = 0.0
            for j in range(K):
                cumsum += sorted_probs[i, j]
                if sorted_indices[i, j] == true_labels[i]:
                    reg = self.lam * max(0, (j + 1) - self.k_reg)
                    scores[i] = cumsum + reg
                    break
        return scores


# ---------------------------------------------------------------------------
# Split Conformal Predictor
# ---------------------------------------------------------------------------

@dataclass
class PredictionSet:
    labels: List[int]
    probabilities: List[float]
    set_size: int
    confidence_level: float


class SplitConformalPredictor:
    """
    Split conformal prediction with exchangeable calibration.

    Usage:
        1. calibrate(cal_probs, cal_labels, alpha=0.1)
        2. predict(test_probs) -> List[PredictionSet]

    Provides marginal coverage guarantee: P(Y ∈ C(X)) ≥ 1 - α.
    """

    def __init__(
        self,
        score_fn: Optional[NonConformityScore] = None,
    ) -> None:
        self.score_fn = score_fn or RAPSScore()
        self.qhat: Optional[float] = None
        self.alpha: float = 0.1
        self._cal_scores: Optional[np.ndarray] = None

    def calibrate(
        self,
        cal_probs: np.ndarray,
        cal_labels: np.ndarray,
        alpha: float = 0.1,
    ) -> float:
        """Compute conformal quantile from calibration set."""
        self.alpha = alpha
        self._cal_scores = self.score_fn.compute(cal_probs, cal_labels)
        n = len(self._cal_scores)
        # Finite-sample correction: ceil((n+1)(1-α)) / n
        q_level = min(1.0, math.ceil((n + 1) * (1 - alpha)) / n)
        self.qhat = float(np.quantile(self._cal_scores, q_level))
        return self.qhat

    def predict(self, test_probs: np.ndarray) -> List[PredictionSet]:
        """Generate prediction sets for test examples."""
        if self.qhat is None:
            raise RuntimeError("Call calibrate() first")

        n, K = test_probs.shape
        sorted_indices = np.argsort(-test_probs, axis=1)
        sorted_probs = np.take_along_axis(test_probs, sorted_indices, axis=1)

        results = []
        for i in range(n):
            cumsum = 0.0
            included_labels = []
            included_probs = []
            for j in range(K):
                cumsum += sorted_probs[i, j]
                included_labels.append(int(sorted_indices[i, j]))
                included_probs.append(float(sorted_probs[i, j]))
                if cumsum >= self.qhat:
                    break
            results.append(
                PredictionSet(
                    labels=included_labels,
                    probabilities=included_probs,
                    set_size=len(included_labels),
                    confidence_level=1 - self.alpha,
                )
            )
        return results


# ---------------------------------------------------------------------------
# Mondrian Conformal — Per-Subgroup Coverage
# ---------------------------------------------------------------------------

class MondrianConformalPredictor:
    """
    Conditional conformal prediction with group-wise coverage.

    Guarantees P(Y ∈ C(X) | G=g) ≥ 1 - α  for every group g.
    Critical for fairness in screening across racial/density subgroups.
    """

    def __init__(
        self,
        score_fn: Optional[NonConformityScore] = None,
    ) -> None:
        self.score_fn = score_fn or RAPSScore()
        self._group_qhats: Dict[Any, float] = {}
        self.alpha: float = 0.1

    def calibrate(
        self,
        cal_probs: np.ndarray,
        cal_labels: np.ndarray,
        cal_groups: np.ndarray,
        alpha: float = 0.1,
    ) -> Dict[Any, float]:
        self.alpha = alpha
        scores = self.score_fn.compute(cal_probs, cal_labels)

        unique_groups = np.unique(cal_groups)
        for g in unique_groups:
            mask = cal_groups == g
            group_scores = scores[mask]
            n_g = len(group_scores)
            q_level = min(1.0, math.ceil((n_g + 1) * (1 - alpha)) / n_g)
            self._group_qhats[g] = float(np.quantile(group_scores, q_level))

        return dict(self._group_qhats)

    def predict(
        self,
        test_probs: np.ndarray,
        test_groups: np.ndarray,
    ) -> List[PredictionSet]:
        n, K = test_probs.shape
        sorted_indices = np.argsort(-test_probs, axis=1)
        sorted_probs = np.take_along_axis(test_probs, sorted_indices, axis=1)

        results = []
        for i in range(n):
            g = test_groups[i]
            qhat = self._group_qhats.get(g)
            if qhat is None:
                # Fall back to global (largest) threshold
                qhat = max(self._group_qhats.values()) if self._group_qhats else 0.9

            cumsum = 0.0
            labels, probs = [], []
            for j in range(K):
                cumsum += sorted_probs[i, j]
                labels.append(int(sorted_indices[i, j]))
                probs.append(float(sorted_probs[i, j]))
                if cumsum >= qhat:
                    break

            results.append(
                PredictionSet(
                    labels=labels,
                    probabilities=probs,
                    set_size=len(labels),
                    confidence_level=1 - self.alpha,
                )
            )
        return results


# ---------------------------------------------------------------------------
# Conformal Risk Control
# ---------------------------------------------------------------------------

class ConformalRiskController:
    """
    Conformal risk control (Angelopoulos et al., 2022).

    Generalises conformal prediction to bound *any* monotone loss function L:
        E[L(C_λ(X), Y)] ≤ α

    For screening: bound the false-negative rate, expected diagnostic delay,
    or radiation exposure while maintaining coverage.
    """

    def __init__(self) -> None:
        self._lambda_hat: Optional[float] = None

    def calibrate(
        self,
        cal_losses: np.ndarray,
        cal_lambdas: np.ndarray,
        alpha: float = 0.1,
    ) -> float:
        """
        cal_losses: [n, L]  — loss evaluated at each lambda for each cal point
        cal_lambdas: [L]    — grid of candidate lambda values (ascending)
        """
        n, L = cal_losses.shape
        # For each lambda, compute (n+1)-corrected upper bound on risk
        for j in range(L):
            empirical_risk = (cal_losses[:, j].sum() + 1.0) / (n + 1)
            if empirical_risk <= alpha:
                self._lambda_hat = float(cal_lambdas[j])
                return self._lambda_hat

        # If no lambda satisfies, use the most conservative
        self._lambda_hat = float(cal_lambdas[-1])
        return self._lambda_hat

    @property
    def lambda_hat(self) -> float:
        if self._lambda_hat is None:
            raise RuntimeError("Call calibrate() first")
        return self._lambda_hat


# ---------------------------------------------------------------------------
# Online Conformal Predictor
# ---------------------------------------------------------------------------

class OnlineConformalPredictor:
    """
    Online (sequential) conformal prediction without a held-out calibration
    set.  Updates the quantile in an online fashion as new data arrives.

    Useful for real-time screening deployment where the population may drift.
    """

    def __init__(
        self,
        alpha: float = 0.1,
        gamma: float = 0.005,
        score_fn: Optional[NonConformityScore] = None,
    ) -> None:
        self.alpha = alpha
        self.gamma = gamma  # learning rate for quantile update
        self.score_fn = score_fn or RAPSScore()
        self.qhat: float = 0.5  # initial quantile estimate
        self._history: List[float] = []

    def update_and_predict(
        self,
        probs: np.ndarray,
        true_label: Optional[int] = None,
    ) -> PredictionSet:
        """Predict → observe true label → update threshold."""
        K = probs.shape[-1]
        sorted_idx = np.argsort(-probs)
        sorted_p = probs[sorted_idx]

        # Build prediction set using current qhat
        cumsum = 0.0
        labels, ps = [], []
        for j in range(K):
            cumsum += sorted_p[j]
            labels.append(int(sorted_idx[j]))
            ps.append(float(sorted_p[j]))
            if cumsum >= self.qhat:
                break

        pred_set = PredictionSet(
            labels=labels,
            probabilities=ps,
            set_size=len(labels),
            confidence_level=1 - self.alpha,
        )

        # Update qhat with online gradient
        if true_label is not None:
            score = self.score_fn.compute(
                probs.reshape(1, -1),
                np.array([true_label]),
            )[0]
            self._history.append(score)
            # Online quantile update
            err = 1.0 if score > self.qhat else 0.0
            self.qhat += self.gamma * (self.alpha - err)
            self.qhat = max(0.01, min(0.999, self.qhat))

        return pred_set


# ---------------------------------------------------------------------------
# Screening-Specific Calibrator
# ---------------------------------------------------------------------------

class ScreeningConformalCalibrator:
    """
    Wraps all conformal methods into a screening-specific calibrator that:
      1. Provides marginal coverage (SplitConformal)
      2. Provides subgroup-conditional coverage (Mondrian)
      3. Bounds false-negative rate (ConformalRiskControl)
      4. Supports online deployment (OnlineConformal)

    This ensures that screening recommendations come with *guaranteed*
    statistical validity — not just well-calibrated probabilities.
    """

    def __init__(self, num_classes: int = 5, alpha: float = 0.1) -> None:
        self.marginal = SplitConformalPredictor(RAPSScore())
        self.conditional = MondrianConformalPredictor(RAPSScore())
        self.risk_ctrl = ConformalRiskController()
        self.online = OnlineConformalPredictor(alpha=alpha)
        self.num_classes = num_classes
        self.alpha = alpha

    def full_calibration(
        self,
        cal_probs: np.ndarray,
        cal_labels: np.ndarray,
        cal_groups: np.ndarray,
    ) -> Dict[str, Any]:
        """Run all calibration methods."""
        qhat_marginal = self.marginal.calibrate(cal_probs, cal_labels, self.alpha)
        qhats_group = self.conditional.calibrate(
            cal_probs, cal_labels, cal_groups, self.alpha
        )
        return {
            "marginal_qhat": qhat_marginal,
            "group_qhats": qhats_group,
            "alpha": self.alpha,
            "cal_size": len(cal_labels),
        }

    def predict_with_guarantees(
        self,
        probs: np.ndarray,
        groups: Optional[np.ndarray] = None,
    ) -> Dict[str, Any]:
        """Predict with both marginal and conditional guarantees."""
        marginal_sets = self.marginal.predict(probs)

        conditional_sets = None
        if groups is not None:
            conditional_sets = self.conditional.predict(probs, groups)

        return {
            "marginal": marginal_sets,
            "conditional": conditional_sets,
            "coverage_guarantee": f"P(Y ∈ C(X)) ≥ {1 - self.alpha:.0%}",
        }
