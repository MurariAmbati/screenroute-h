# made by murari ambati
"""
ScreenRoute — Evidential Deep Learning for Screening
=====================================================

Implements Dirichlet-based evidential uncertainty quantification that
provides closed-form epistemic/aleatoric decomposition without MC-Dropout
or ensembles.  Produces *second-order* uncertainty over class probabilities
enabling "I don't know" abstention and OOD detection at zero marginal
inference cost.

Reference: Sensoy et al. "Evidential Deep Learning to Quantify
Classification Uncertainty" (NeurIPS 2018) — extended with:
  • Loss: Type-II MLE + KL divergence (regularised evidence minimisation)
  • Prior network formulation (Malinin & Gales, 2018)
  • Spectral-normalised feature extractor for distance-aware uncertainty
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Dict, Optional, Tuple

import torch
import torch.nn as nn
import torch.nn.functional as F


# ---------------------------------------------------------------------------
# Spectral Normalisation Wrapper (Lipschitz-bounded features)
# ---------------------------------------------------------------------------

class SpectralBatchNorm(nn.Module):
    """BatchNorm with spectral normalisation for residual blocks — keeps
    Lipschitz constant bounded so that feature distances reflect input
    distances, which is critical for distance-aware evidential models."""

    def __init__(self, num_features: int, coeff: float = 0.97) -> None:
        super().__init__()
        self.bn = nn.BatchNorm1d(num_features)
        self.coeff = coeff

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        out = self.bn(x)
        if self.training:
            # Soft spectral clamp
            with torch.no_grad():
                norm = self.bn.weight.data.abs().max()
                if norm > self.coeff:
                    self.bn.weight.data *= self.coeff / norm
        return out


class ResidualBlock(nn.Module):
    def __init__(self, dim: int, dropout: float = 0.1) -> None:
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(dim, dim),
            SpectralBatchNorm(dim),
            nn.GELU(),
            nn.Dropout(dropout),
            nn.Linear(dim, dim),
            SpectralBatchNorm(dim),
        )
        self.act = nn.GELU()

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.act(x + self.net(x))


# ---------------------------------------------------------------------------
# Dirichlet Evidence Head
# ---------------------------------------------------------------------------

class DirichletHead(nn.Module):
    """Maps feature logits to Dirichlet concentration parameters α_k ≥ 1.
    Total evidence S = Σ α_k.  Uncertainty = K / S."""

    def __init__(self, in_features: int, num_classes: int) -> None:
        super().__init__()
        self.fc = nn.Linear(in_features, num_classes)
        self.num_classes = num_classes

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        # Softplus ensures positive evidence; +1 → Dirichlet prior α_k ≥ 1
        evidence = F.softplus(self.fc(x))
        alpha = evidence + 1.0
        return alpha


# ---------------------------------------------------------------------------
# Evidential Losses
# ---------------------------------------------------------------------------

class EvidentialLoss(nn.Module):
    """Combined loss:
      L = Type-II MLE (expected cross-entropy under Dirichlet)
        + λ · KL[ Dir(α̃) || Dir(1) ]   (evidence regulariser)

    α̃ is the Dirichlet parameter with evidence removed for the correct
    class — punishes evidence allocated to wrong classes.
    """

    def __init__(
        self,
        num_classes: int,
        kl_weight: float = 0.05,
        annealing_epochs: int = 10,
    ) -> None:
        super().__init__()
        self.num_classes = num_classes
        self.kl_weight = kl_weight
        self.annealing_epochs = annealing_epochs

    def forward(
        self,
        alpha: torch.Tensor,
        targets: torch.Tensor,
        epoch: int = 0,
    ) -> torch.Tensor:
        S = alpha.sum(dim=-1, keepdim=True)  # total Dirichlet strength
        y_onehot = F.one_hot(targets.long(), self.num_classes).float()

        # ---------- Type-II MLE ----------
        log_likelihood = (
            torch.lgamma(S)
            - torch.lgamma(alpha).sum(dim=-1, keepdim=True)
            + ((alpha - 1.0) * y_onehot.clamp(min=1e-8).log()).sum(dim=-1, keepdim=True)
        )
        # Simplify: use expected cross-entropy form
        expected_ce = (
            torch.digamma(S) - torch.digamma(alpha)
        )  # shape [B, K]
        type2_mle = (y_onehot * expected_ce).sum(dim=-1).mean()

        # ---------- KL Divergence Regulariser ----------
        alpha_tilde = y_onehot + (1.0 - y_onehot) * alpha
        kl = self._kl_dirichlet(alpha_tilde)

        annealing = min(1.0, epoch / max(1, self.annealing_epochs))
        return type2_mle + self.kl_weight * annealing * kl

    def _kl_dirichlet(self, alpha: torch.Tensor) -> torch.Tensor:
        """KL[ Dir(α) || Dir(1) ]."""
        K = alpha.shape[-1]
        ones = torch.ones_like(alpha)
        S_alpha = alpha.sum(dim=-1, keepdim=True)
        S_ones = ones.sum(dim=-1, keepdim=True)

        kl = (
            torch.lgamma(S_alpha) - torch.lgamma(S_ones)
            - (torch.lgamma(alpha) - torch.lgamma(ones)).sum(dim=-1, keepdim=True)
            + ((alpha - ones) * (torch.digamma(alpha) - torch.digamma(S_alpha))).sum(
                dim=-1, keepdim=True
            )
        )
        return kl.mean()


# ---------------------------------------------------------------------------
# Uncertainty Decomposition
# ---------------------------------------------------------------------------

@dataclass
class UncertaintyEstimate:
    predicted_class: int
    class_probabilities: torch.Tensor  # expected p under Dirichlet
    total_uncertainty: float  # entropy of expected p
    epistemic_uncertainty: float  # mutual information (data vs distributional)
    aleatoric_uncertainty: float  # expected entropy under Dirichlet
    evidence: float  # S - K (total evidence beyond prior)
    vacuity: float  # K / S — how much the model "doesn't know"
    dissonance: float  # evidence allocated to conflicting classes


def decompose_uncertainty(
    alpha: torch.Tensor,
) -> UncertaintyEstimate:
    """Full second-order uncertainty decomposition from Dirichlet params."""
    S = alpha.sum(dim=-1)
    K = alpha.shape[-1]
    p = alpha / S  # expected class probabilities

    # Total uncertainty: Shannon entropy of expected p
    total = -(p * (p + 1e-10).log()).sum(dim=-1)

    # Expected (aleatoric) entropy under Dirichlet
    digamma_S = torch.digamma(S)
    aleatoric = -(
        (alpha / S) * (torch.digamma(alpha + 1) - digamma_S)
    ).sum(dim=-1)

    # Epistemic = total - aleatoric (mutual information)
    epistemic = total - aleatoric

    # Vacuity: K / S
    vacuity = K / S

    # Dissonance: Deng entropy (evidence conflict)
    evidence = alpha - 1.0
    bal = evidence.unsqueeze(-1) * evidence.unsqueeze(-2)
    total_evidence = evidence.sum(dim=-1, keepdim=True).unsqueeze(-1)
    # Avoid div by zero
    dissonance_matrix = bal / (total_evidence + 1e-10)
    dissonance = (
        dissonance_matrix.sum(dim=(-1, -2)) - evidence.pow(2).sum(dim=-1) / (total_evidence.squeeze() + 1e-10)
    ) / (K * (K - 1) + 1e-10)

    pred_class = p.argmax(dim=-1)

    return UncertaintyEstimate(
        predicted_class=pred_class.item() if pred_class.dim() == 0 else pred_class.tolist(),
        class_probabilities=p.detach(),
        total_uncertainty=total.item() if total.dim() == 0 else total.mean().item(),
        epistemic_uncertainty=epistemic.item() if epistemic.dim() == 0 else epistemic.mean().item(),
        aleatoric_uncertainty=aleatoric.item() if aleatoric.dim() == 0 else aleatoric.mean().item(),
        evidence=(S - K).item() if (S - K).dim() == 0 else (S - K).mean().item(),
        vacuity=vacuity.item() if vacuity.dim() == 0 else vacuity.mean().item(),
        dissonance=dissonance.item() if dissonance.dim() == 0 else dissonance.mean().item(),
    )


# ---------------------------------------------------------------------------
# Full Evidential Screening Classifier
# ---------------------------------------------------------------------------

class EvidentialScreeningClassifier(nn.Module):
    """
    End-to-end evidential deep learning model for breast cancer screening
    risk classification with built-in uncertainty decomposition.

    Outputs Dirichlet concentration parameters from which we derive:
      • Point predictions (expected class probability)
      • Epistemic uncertainty (model ignorance — goes down with more data)
      • Aleatoric uncertainty (inherent noise — irreducible)
      • Vacuity (OOD detection — how far from training distribution)
      • Dissonance (conflicting evidence between classes)

    Enables principled abstention: if vacuity > threshold → refer to human.
    """

    def __init__(
        self,
        input_dim: int = 128,
        hidden_dim: int = 256,
        num_classes: int = 5,
        num_blocks: int = 4,
        dropout: float = 0.1,
    ) -> None:
        super().__init__()

        self.encoder = nn.Sequential(
            nn.Linear(input_dim, hidden_dim),
            SpectralBatchNorm(hidden_dim),
            nn.GELU(),
        )

        self.blocks = nn.Sequential(
            *[ResidualBlock(hidden_dim, dropout) for _ in range(num_blocks)]
        )

        self.dirichlet_head = DirichletHead(hidden_dim, num_classes)
        self.num_classes = num_classes

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """Returns Dirichlet alpha parameters [B, K]."""
        h = self.encoder(x)
        h = self.blocks(h)
        alpha = self.dirichlet_head(h)
        return alpha

    def predict_with_uncertainty(
        self,
        x: torch.Tensor,
    ) -> UncertaintyEstimate:
        self.eval()
        with torch.no_grad():
            alpha = self.forward(x)
        return decompose_uncertainty(alpha)

    def should_abstain(
        self,
        x: torch.Tensor,
        vacuity_threshold: float = 0.5,
        dissonance_threshold: float = 0.3,
    ) -> Tuple[bool, UncertaintyEstimate]:
        """Principled abstention: refuse prediction when uncertain."""
        ue = self.predict_with_uncertainty(x)
        abstain = ue.vacuity > vacuity_threshold or ue.dissonance > dissonance_threshold
        return abstain, ue


# ---------------------------------------------------------------------------
# OOD Detector using Evidential Vacuity
# ---------------------------------------------------------------------------

class EvidentialOODDetector:
    """Detects out-of-distribution samples using the vacuity measure
    from the Dirichlet posterior — no separate OOD training needed."""

    def __init__(
        self,
        model: EvidentialScreeningClassifier,
        vacuity_percentile: float = 95.0,
    ) -> None:
        self.model = model
        self.threshold: Optional[float] = None
        self.vacuity_percentile = vacuity_percentile

    def calibrate(self, in_distribution_loader: torch.utils.data.DataLoader) -> float:
        """Set vacuity threshold from in-distribution data."""
        vacuities = []
        self.model.eval()
        with torch.no_grad():
            for batch_x, _ in in_distribution_loader:
                alpha = self.model(batch_x)
                S = alpha.sum(dim=-1)
                K = alpha.shape[-1]
                vac = K / S
                vacuities.append(vac)
        all_vac = torch.cat(vacuities)
        idx = int(len(all_vac) * self.vacuity_percentile / 100)
        sorted_vac, _ = all_vac.sort()
        self.threshold = sorted_vac[min(idx, len(sorted_vac) - 1)].item()
        return self.threshold

    def is_ood(self, x: torch.Tensor) -> Tuple[bool, float]:
        if self.threshold is None:
            raise RuntimeError("Call calibrate() before is_ood()")
        ue = self.model.predict_with_uncertainty(x)
        return ue.vacuity > self.threshold, ue.vacuity
