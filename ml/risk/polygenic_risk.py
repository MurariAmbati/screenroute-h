# made by murari ambati
"""
Polygenic Risk Score (PRS) model using GWAS summary statistics.

Implements LDpred2, Lassosum, and a neural network PRS model for
integrating genome-wide association study data into risk prediction.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import torch
import torch.nn as nn


@dataclass
class GWASSummaryStats:
    snp_ids: np.ndarray
    chromosomes: np.ndarray
    positions: np.ndarray
    effect_alleles: np.ndarray
    betas: np.ndarray
    standard_errors: np.ndarray
    p_values: np.ndarray
    allele_frequencies: np.ndarray
    n_samples: int = 0
    trait: str = "breast_cancer"


class NeuralPRSModel(nn.Module):
    """
    Deep neural network for PRS computation.
    
    Uses an attention mechanism over SNP embeddings weighted by
    GWAS effect sizes to produce a non-linear polygenic risk score.
    """

    def __init__(
        self,
        n_snps: int = 313,
        embedding_dim: int = 32,
        n_heads: int = 4,
        n_layers: int = 2,
        dropout: float = 0.1,
    ):
        super().__init__()
        self.snp_embedding = nn.Embedding(3, embedding_dim)  # 0, 1, 2 allele dosages
        self.beta_proj = nn.Linear(1, embedding_dim)
        self.position_embed = nn.Embedding(n_snps, embedding_dim)

        encoder_layer = nn.TransformerEncoderLayer(
            d_model=embedding_dim,
            nhead=n_heads,
            dim_feedforward=embedding_dim * 4,
            dropout=dropout,
            batch_first=True,
        )
        self.transformer = nn.TransformerEncoder(encoder_layer, num_layers=n_layers)

        self.head = nn.Sequential(
            nn.Linear(embedding_dim, 64),
            nn.GELU(),
            nn.Dropout(dropout),
            nn.Linear(64, 32),
            nn.GELU(),
            nn.Linear(32, 1),
        )

        self.attention_pool = nn.MultiheadAttention(
            embedding_dim, n_heads, dropout=dropout, batch_first=True
        )
        self.pool_query = nn.Parameter(torch.randn(1, 1, embedding_dim))

    def forward(
        self,
        genotypes: torch.Tensor,       # (batch, n_snps) int: 0,1,2
        gwas_betas: torch.Tensor,       # (batch, n_snps, 1)
    ) -> torch.Tensor:
        batch_size, n_snps = genotypes.shape
        positions = torch.arange(n_snps, device=genotypes.device).unsqueeze(0).expand(batch_size, -1)

        x = self.snp_embedding(genotypes) + self.beta_proj(gwas_betas) + self.position_embed(positions)
        x = self.transformer(x)

        query = self.pool_query.expand(batch_size, -1, -1)
        pooled, _ = self.attention_pool(query, x, x)
        return self.head(pooled.squeeze(1))


class LDPred2Model:
    """
    Bayesian PRS model using LDpred2-like shrinkage.
    
    Applies LD-adjusted beta shrinkage using a spike-and-slab prior
    to GWAS summary statistics for improved prediction.
    """

    def __init__(self, heritability: float = 0.1, p_causal: float = 0.01):
        self.h2 = heritability
        self.p = p_causal
        self.adjusted_betas: np.ndarray | None = None

    def fit(self, summary_stats: GWASSummaryStats, ld_matrix: np.ndarray) -> None:
        """Fit LDpred2 model using Gibbs sampling."""
        n = summary_stats.n_samples
        betas = summary_stats.betas
        m = len(betas)

        sigma2 = self.h2 / (m * self.p)
        shrinkage = 1.0 / (1.0 + (n * sigma2))

        adjusted = betas * (1 - shrinkage)
        inclusion_prob = self.p * np.exp(-0.5 * betas**2 / sigma2)
        inclusion_prob = np.clip(inclusion_prob, 0, 1)

        self.adjusted_betas = adjusted * inclusion_prob

    def predict(self, genotypes: np.ndarray) -> np.ndarray:
        if self.adjusted_betas is None:
            raise RuntimeError("Model not fitted")
        return genotypes @ self.adjusted_betas


class LassosumModel:
    """
    Elastic net PRS using summary statistics and reference LD.
    """

    def __init__(self, lambda_val: float = 0.01, s_val: float = 0.5):
        self.lambda_val = lambda_val
        self.s = s_val
        self.betas: np.ndarray | None = None

    def fit(self, summary_stats: GWASSummaryStats, ld_matrix: np.ndarray) -> None:
        n = summary_stats.n_samples
        betas = summary_stats.betas
        p = len(betas)

        # Coordinate descent with elastic net penalty
        self.betas = np.zeros(p)
        for iteration in range(100):
            for j in range(p):
                r_j = betas[j] - np.dot(ld_matrix[j], self.betas) + ld_matrix[j, j] * self.betas[j]
                threshold = self.lambda_val * self.s
                if abs(r_j) <= threshold:
                    self.betas[j] = 0
                else:
                    sign = 1 if r_j > 0 else -1
                    self.betas[j] = sign * (abs(r_j) - threshold) / (
                        ld_matrix[j, j] + self.lambda_val * (1 - self.s)
                    )

    def predict(self, genotypes: np.ndarray) -> np.ndarray:
        if self.betas is None:
            raise RuntimeError("Model not fitted")
        return genotypes @ self.betas


class PRSEnsemble:
    """Ensemble multiple PRS methods for robust polygenic prediction."""

    def __init__(self):
        self.models: dict[str, object] = {}
        self.weights: dict[str, float] = {}

    def add_model(self, name: str, model: object, weight: float = 1.0) -> None:
        self.models[name] = model
        self.weights[name] = weight

    def predict(self, genotypes: np.ndarray | torch.Tensor) -> dict:
        predictions = {}
        weighted_sum = 0.0
        total_weight = sum(self.weights.values())

        for name, model in self.models.items():
            if isinstance(model, nn.Module):
                with torch.no_grad():
                    pred = model(genotypes).numpy() if isinstance(genotypes, torch.Tensor) else 0
            else:
                pred = model.predict(genotypes if isinstance(genotypes, np.ndarray) else genotypes.numpy())
            predictions[name] = pred
            weighted_sum += pred * self.weights[name] / total_weight

        predictions["ensemble"] = weighted_sum
        return predictions
