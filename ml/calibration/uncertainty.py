# made by murari ambati
"""
Uncertainty quantification module.

Provides multiple approaches to quantifying prediction uncertainty:
- Monte Carlo Dropout
- Deep Ensembles
- Evidential Deep Learning
- Conformal Prediction with adaptive coverage
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F


@dataclass
class UncertaintyEstimate:
    mean: float
    aleatoric: float
    epistemic: float
    total: float
    confidence_interval: tuple[float, float]
    calibration_score: float = 0.0
    n_samples: int = 0


class MCDropoutEstimator:
    """Monte Carlo Dropout for epistemic uncertainty estimation."""

    def __init__(self, model: nn.Module, n_forward_passes: int = 50):
        self.model = model
        self.n_passes = n_forward_passes

    @torch.no_grad()
    def estimate(self, x: torch.Tensor) -> UncertaintyEstimate:
        self.model.train()  # Keep dropout active
        predictions = []

        for _ in range(self.n_passes):
            pred = self.model(x)
            if isinstance(pred, dict):
                pred = pred.get("risk_scores", pred.get("logits", list(pred.values())[0]))
            predictions.append(pred.cpu())

        preds = torch.stack(predictions)
        mean = preds.mean(dim=0).item()
        epistemic = preds.var(dim=0).item()

        self.model.eval()
        return UncertaintyEstimate(
            mean=mean,
            aleatoric=0.0,
            epistemic=epistemic,
            total=epistemic,
            confidence_interval=(
                float(np.percentile(preds.numpy(), 5)),
                float(np.percentile(preds.numpy(), 95)),
            ),
            n_samples=self.n_passes,
        )


class DeepEnsembleEstimator:
    """Deep ensemble for combined aleatoric + epistemic uncertainty."""

    def __init__(self, models: list[nn.Module]):
        self.models = models

    @torch.no_grad()
    def estimate(self, x: torch.Tensor) -> UncertaintyEstimate:
        means = []
        variances = []

        for model in self.models:
            model.eval()
            pred = model(x)
            if isinstance(pred, dict):
                mu = pred.get("mean", pred.get("risk_scores", list(pred.values())[0]))
                var = pred.get("variance", torch.zeros_like(mu))
            elif pred.size(-1) == 2:
                mu, log_var = pred.chunk(2, dim=-1)
                var = torch.exp(log_var)
            else:
                mu = pred
                var = torch.zeros_like(mu)

            means.append(mu.cpu())
            variances.append(var.cpu())

        means_t = torch.stack(means)
        vars_t = torch.stack(variances)

        ensemble_mean = means_t.mean(dim=0).item()
        aleatoric = vars_t.mean(dim=0).item()
        epistemic = means_t.var(dim=0).item()
        total = aleatoric + epistemic

        all_preds = means_t.squeeze()
        return UncertaintyEstimate(
            mean=ensemble_mean,
            aleatoric=aleatoric,
            epistemic=epistemic,
            total=total,
            confidence_interval=(
                float(ensemble_mean - 1.96 * np.sqrt(total)),
                float(ensemble_mean + 1.96 * np.sqrt(total)),
            ),
            n_samples=len(self.models),
        )


class EvidentialRiskHead(nn.Module):
    """
    Evidential Deep Learning head for risk prediction.
    
    Outputs parameters of a Normal-Inverse-Gamma distribution,
    providing closed-form uncertainty decomposition.
    """

    def __init__(self, input_dim: int = 64):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(input_dim, 32),
            nn.GELU(),
            nn.Linear(32, 4),  # gamma, nu, alpha, beta
        )

    def forward(self, x: torch.Tensor) -> dict[str, torch.Tensor]:
        out = self.net(x)
        gamma = out[..., 0]           # predicted mean
        nu = F.softplus(out[..., 1]) + 1e-6     # virtual evidence for mean
        alpha = F.softplus(out[..., 2]) + 1.0   # virtual evidence for variance
        beta = F.softplus(out[..., 3]) + 1e-6   # scale parameter

        aleatoric = beta / (alpha - 1 + 1e-6)
        epistemic = aleatoric / (nu + 1e-6)

        return {
            "mean": gamma,
            "aleatoric": aleatoric,
            "epistemic": epistemic,
            "total_uncertainty": aleatoric + epistemic,
            "nig_params": {"gamma": gamma, "nu": nu, "alpha": alpha, "beta": beta},
        }


def evidential_loss(
    predictions: dict[str, torch.Tensor],
    targets: torch.Tensor,
    lambda_coeff: float = 0.1,
) -> torch.Tensor:
    """NIG loss with evidence regularization for evidential deep learning."""
    gamma = predictions["nig_params"]["gamma"]
    nu = predictions["nig_params"]["nu"]
    alpha = predictions["nig_params"]["alpha"]
    beta = predictions["nig_params"]["beta"]

    twoBlambda = 2 * beta * (1 + nu)
    nll = (
        0.5 * torch.log(torch.tensor(torch.pi) / (nu + 1e-6))
        - alpha * torch.log(twoBlambda + 1e-6)
        + (alpha + 0.5) * torch.log((targets - gamma) ** 2 * nu + twoBlambda + 1e-6)
        + torch.lgamma(alpha)
        - torch.lgamma(alpha + 0.5)
    )

    # Evidence regularization
    evidence = 2 * nu + alpha
    reg = lambda_coeff * (targets - gamma).abs() * evidence

    return (nll + reg).mean()


class AdaptiveConformalPredictor:
    """
    Adaptive Conformal Prediction with coverage guarantees.
    
    Provides distribution-free prediction intervals with adaptive
    step-size calibration for streaming/online settings.
    """

    def __init__(self, target_coverage: float = 0.90, step_size: float = 0.01):
        self.target_coverage = target_coverage
        self.step_size = step_size
        self.alpha_t = 1 - target_coverage
        self.calibration_scores: list[float] = []

    def calibrate(
        self,
        predictions: np.ndarray,
        targets: np.ndarray,
    ) -> float:
        """Compute conformal scores on calibration data."""
        scores = np.abs(predictions - targets)
        self.calibration_scores = sorted(scores.tolist())
        n = len(self.calibration_scores)
        q_level = np.ceil((n + 1) * self.target_coverage) / n
        quantile = float(np.quantile(self.calibration_scores, min(q_level, 1.0)))
        return quantile

    def predict_interval(
        self,
        prediction: float,
        quantile: float | None = None,
    ) -> tuple[float, float]:
        if quantile is None:
            n = len(self.calibration_scores)
            q_level = np.ceil((n + 1) * (1 - self.alpha_t)) / n
            quantile = float(np.quantile(self.calibration_scores, min(q_level, 1.0)))

        return (prediction - quantile, prediction + quantile)

    def update_online(self, true_value: float, predicted_interval: tuple[float, float]) -> None:
        """Online update of alpha_t for adaptive coverage."""
        covered = predicted_interval[0] <= true_value <= predicted_interval[1]
        err_t = 1.0 if not covered else 0.0
        self.alpha_t = self.alpha_t + self.step_size * (self.target_coverage - (1 - err_t))
        self.alpha_t = max(0.01, min(0.99, self.alpha_t))
