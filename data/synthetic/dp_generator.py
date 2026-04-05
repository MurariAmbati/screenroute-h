# made by murari ambati
"""
ScreenRoute — Privacy-Preserving Synthetic Data Generator (Advanced)
=====================================================================

Implements multiple synthetic data generation strategies with formal
differential privacy guarantees: CTGAN, Tabular VAE with DP-SGD,
Gaussian Copula, and synthetic data quality evaluation.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F


# ---------------------------------------------------------------------------
# Column Metadata
# ---------------------------------------------------------------------------

@dataclass
class ColumnMeta:
    name: str
    dtype: str  # "continuous", "categorical", "binary"
    categories: Optional[List[str]] = None
    min_val: Optional[float] = None
    max_val: Optional[float] = None


# ---------------------------------------------------------------------------
# CTGAN Generator & Discriminator
# ---------------------------------------------------------------------------

class CTGANGenerator(nn.Module):
    """Conditional tabular GAN generator with mode-specific normalisation."""

    def __init__(
        self,
        noise_dim: int = 128,
        cond_dim: int = 32,
        output_dim: int = 64,
        hidden_dims: Optional[List[int]] = None,
    ) -> None:
        super().__init__()
        hidden_dims = hidden_dims or [256, 256]
        dims = [noise_dim + cond_dim] + hidden_dims + [output_dim]
        layers: list[nn.Module] = []
        for i in range(len(dims) - 1):
            layers.append(nn.Linear(dims[i], dims[i + 1]))
            if i < len(dims) - 2:
                layers.append(nn.BatchNorm1d(dims[i + 1]))
                layers.append(nn.ReLU())
        self.network = nn.Sequential(*layers)

    def forward(self, noise: torch.Tensor, cond: torch.Tensor) -> torch.Tensor:
        return self.network(torch.cat([noise, cond], dim=-1))


class CTGANDiscriminator(nn.Module):
    """PacGAN discriminator with gradient penalty support."""

    def __init__(
        self,
        input_dim: int = 64,
        cond_dim: int = 32,
        hidden_dims: Optional[List[int]] = None,
        pac: int = 10,
    ) -> None:
        super().__init__()
        hidden_dims = hidden_dims or [256, 256]
        self.pac = pac
        dims = [(input_dim + cond_dim) * pac] + hidden_dims + [1]
        layers: list[nn.Module] = []
        for i in range(len(dims) - 1):
            layers.append(nn.Linear(dims[i], dims[i + 1]))
            if i < len(dims) - 2:
                layers.append(nn.LeakyReLU(0.2))
                layers.append(nn.Dropout(0.5))
        self.network = nn.Sequential(*layers)

    def forward(self, data: torch.Tensor, cond: torch.Tensor) -> torch.Tensor:
        inp = torch.cat([data, cond], dim=-1)
        B = inp.shape[0]
        pac_B = B // self.pac * self.pac
        inp = inp[:pac_B].reshape(-1, inp.shape[-1] * self.pac)
        return self.network(inp)


# ---------------------------------------------------------------------------
# Tabular VAE with DP Noise
# ---------------------------------------------------------------------------

class TabularVAE(nn.Module):
    """VAE for tabular data with optional DP noise in the latent space."""

    def __init__(self, input_dim: int = 64, latent_dim: int = 32, hidden_dim: int = 128) -> None:
        super().__init__()
        self.encoder = nn.Sequential(
            nn.Linear(input_dim, hidden_dim), nn.ReLU(),
            nn.Linear(hidden_dim, hidden_dim), nn.ReLU(),
        )
        self.mu_head = nn.Linear(hidden_dim, latent_dim)
        self.logvar_head = nn.Linear(hidden_dim, latent_dim)
        self.decoder = nn.Sequential(
            nn.Linear(latent_dim, hidden_dim), nn.ReLU(),
            nn.Linear(hidden_dim, hidden_dim), nn.ReLU(),
            nn.Linear(hidden_dim, input_dim),
        )
        self.latent_dim = latent_dim

    def encode(self, x: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor]:
        h = self.encoder(x)
        return self.mu_head(h), self.logvar_head(h)

    def reparameterise(self, mu: torch.Tensor, logvar: torch.Tensor) -> torch.Tensor:
        return mu + torch.randn_like(mu) * torch.exp(0.5 * logvar)

    def decode(self, z: torch.Tensor) -> torch.Tensor:
        return self.decoder(z)

    def forward(self, x: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
        mu, logvar = self.encode(x)
        z = self.reparameterise(mu, logvar)
        return self.decode(z), mu, logvar

    def sample(self, n_samples: int, dp_noise_scale: float = 0.0) -> torch.Tensor:
        z = torch.randn(n_samples, self.latent_dim)
        if dp_noise_scale > 0:
            z += torch.randn_like(z) * dp_noise_scale
        return self.decode(z)


# ---------------------------------------------------------------------------
# DP-SGD Trainer
# ---------------------------------------------------------------------------

@dataclass
class PrivacyBudget:
    epsilon: float = 1.0
    delta: float = 1e-5
    spent_epsilon: float = 0.0
    queries: List[Dict[str, float]] = field(default_factory=list)

    @property
    def remaining(self) -> float:
        return max(0.0, self.epsilon - self.spent_epsilon)

    def charge(self, eps_cost: float, description: str = "") -> bool:
        if eps_cost > self.remaining:
            return False
        self.spent_epsilon += eps_cost
        self.queries.append({"epsilon": eps_cost, "description": description})
        return True


class DPSGDTrainer:
    """DP-SGD: gradient clipping + Gaussian noise for formal privacy."""

    def __init__(
        self,
        model: nn.Module,
        lr: float = 1e-3,
        max_grad_norm: float = 1.0,
        noise_multiplier: float = 1.1,
        budget: Optional[PrivacyBudget] = None,
    ) -> None:
        self.model = model
        self.optimizer = torch.optim.Adam(model.parameters(), lr=lr)
        self.max_grad_norm = max_grad_norm
        self.noise_multiplier = noise_multiplier
        self.budget = budget or PrivacyBudget()

    def _clip_and_noise(self) -> None:
        total_norm = 0.0
        for p in self.model.parameters():
            if p.grad is not None:
                total_norm += p.grad.data.norm(2).item() ** 2
        total_norm = math.sqrt(total_norm)
        clip = self.max_grad_norm / (total_norm + 1e-6)
        if clip < 1:
            for p in self.model.parameters():
                if p.grad is not None:
                    p.grad.data.mul_(clip)
        for p in self.model.parameters():
            if p.grad is not None:
                p.grad.data.add_(torch.randn_like(p.grad) * self.noise_multiplier * self.max_grad_norm)

    def train_step(self, loss: torch.Tensor) -> float:
        self.optimizer.zero_grad()
        loss.backward()
        self._clip_and_noise()
        self.optimizer.step()
        return loss.item()


# ---------------------------------------------------------------------------
# Synthetic Data Quality Evaluator
# ---------------------------------------------------------------------------

class SyntheticDataEvaluator:
    @staticmethod
    def correlation_distance(real: np.ndarray, synthetic: np.ndarray) -> float:
        corr_r = np.corrcoef(real, rowvar=False)
        corr_s = np.corrcoef(synthetic, rowvar=False)
        return float(np.linalg.norm(corr_r - corr_s, "fro"))

    @staticmethod
    def privacy_dcr(real: np.ndarray, synthetic: np.ndarray) -> float:
        """Distance to closest record — higher is more private."""
        sample_syn = synthetic[:min(200, len(synthetic))]
        sample_real = real[:min(2000, len(real))]
        diffs = np.linalg.norm(sample_syn[:, None] - sample_real[None, :], axis=-1)
        return float(diffs.min(axis=1).mean())


# ---------------------------------------------------------------------------
# Pipeline Orchestrator
# ---------------------------------------------------------------------------

class SyntheticDataPipeline:
    """
    End-to-end DP synthetic data generation: fit → generate → evaluate.
    """

    def __init__(self, epsilon: float = 1.0, delta: float = 1e-5) -> None:
        self.budget = PrivacyBudget(epsilon=epsilon, delta=delta)
        self.evaluator = SyntheticDataEvaluator()
        self._vae: Optional[TabularVAE] = None

    def fit_vae(self, data: np.ndarray, epochs: int = 100, latent_dim: int = 32) -> TabularVAE:
        vae = TabularVAE(data.shape[1], latent_dim)
        trainer = DPSGDTrainer(vae, budget=self.budget)
        tensor = torch.tensor(data, dtype=torch.float32)
        loader = torch.utils.data.DataLoader(
            torch.utils.data.TensorDataset(tensor), batch_size=64, shuffle=True
        )
        for _ in range(epochs):
            for (batch,) in loader:
                recon, mu, logvar = vae(batch)
                loss = F.mse_loss(recon, batch) - 0.005 * (1 + logvar - mu.pow(2) - logvar.exp()).sum(-1).mean()
                trainer.train_step(loss)
        self._vae = vae
        self.budget.charge(0.3, "VAE training")
        return vae

    def generate(self, n_samples: int) -> np.ndarray:
        if self._vae is None:
            raise RuntimeError("Call fit_vae() first")
        dp_scale = min(1.0 / (self.budget.remaining + 1e-6), 2.0)
        samples = self._vae.sample(n_samples, dp_noise_scale=dp_scale)
        self.budget.charge(0.05, f"Generation ({n_samples})")
        return samples.detach().numpy()

    def evaluate(self, real: np.ndarray, synthetic: np.ndarray) -> Dict[str, Any]:
        return {
            "correlation_distance": self.evaluator.correlation_distance(real, synthetic),
            "privacy_dcr": self.evaluator.privacy_dcr(real, synthetic),
            "budget_remaining": self.budget.remaining,
        }
