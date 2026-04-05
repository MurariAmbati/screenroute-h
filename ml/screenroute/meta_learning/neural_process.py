# made by murari ambati
"""
ScreenRoute — Attentive Neural Process Meta-Learner
====================================================

Implements Attentive Neural Processes (ANP) for few-shot risk prediction
at new clinical sites with minimal data.  Combines:
  • Deterministic path (cross-attention) for precise predictions
  • Latent path (stochastic global variable) for coherent uncertainty
  • Functional prior over screening risk functions

This enables rapid site adaptation: a new hospital with only 50-100 patients
can immediately get calibrated risk predictions by conditioning on its
small dataset, leveraging the meta-learned prior from all training sites.

Reference: Kim et al. "Attentive Neural Processes" (ICLR 2019)
"""

from __future__ import annotations

import math
from typing import Dict, List, Optional, Tuple

import torch
import torch.nn as nn
import torch.nn.functional as F
from torch.distributions import Normal, kl_divergence


# ---------------------------------------------------------------------------
# MLP building block
# ---------------------------------------------------------------------------

def _build_mlp(
    dims: List[int],
    activation: str = "gelu",
    dropout: float = 0.1,
) -> nn.Sequential:
    layers: list[nn.Module] = []
    act = nn.GELU() if activation == "gelu" else nn.ReLU()
    for i in range(len(dims) - 1):
        layers.append(nn.Linear(dims[i], dims[i + 1]))
        if i < len(dims) - 2:
            layers.append(nn.LayerNorm(dims[i + 1]))
            layers.append(act)
            layers.append(nn.Dropout(dropout))
    return nn.Sequential(*layers)


# ---------------------------------------------------------------------------
# Cross-Attention Module
# ---------------------------------------------------------------------------

class MultiHeadCrossAttention(nn.Module):
    """Multi-head cross-attention from target queries to context keys/values."""

    def __init__(self, d_model: int, n_heads: int = 4, dropout: float = 0.1) -> None:
        super().__init__()
        assert d_model % n_heads == 0
        self.n_heads = n_heads
        self.d_k = d_model // n_heads
        self.W_q = nn.Linear(d_model, d_model)
        self.W_k = nn.Linear(d_model, d_model)
        self.W_v = nn.Linear(d_model, d_model)
        self.W_o = nn.Linear(d_model, d_model)
        self.dropout = nn.Dropout(dropout)
        self.scale = math.sqrt(self.d_k)

    def forward(
        self,
        queries: torch.Tensor,   # [B, T, D]
        keys: torch.Tensor,      # [B, C, D]
        values: torch.Tensor,    # [B, C, D]
    ) -> torch.Tensor:
        B, T, D = queries.shape
        C = keys.shape[1]

        q = self.W_q(queries).view(B, T, self.n_heads, self.d_k).transpose(1, 2)
        k = self.W_k(keys).view(B, C, self.n_heads, self.d_k).transpose(1, 2)
        v = self.W_v(values).view(B, C, self.n_heads, self.d_k).transpose(1, 2)

        attn = torch.matmul(q, k.transpose(-2, -1)) / self.scale  # [B, H, T, C]
        attn = self.dropout(F.softmax(attn, dim=-1))
        out = torch.matmul(attn, v)  # [B, H, T, d_k]
        out = out.transpose(1, 2).contiguous().view(B, T, D)
        return self.W_o(out)


# ---------------------------------------------------------------------------
# Deterministic Encoder (cross-attention path)
# ---------------------------------------------------------------------------

class DeterministicEncoder(nn.Module):
    """Produces a deterministic representation for each target by
    attending to the context set."""

    def __init__(self, x_dim: int, y_dim: int, hidden_dim: int, n_heads: int = 4) -> None:
        super().__init__()
        self.context_encoder = _build_mlp([x_dim + y_dim, hidden_dim, hidden_dim])
        self.target_encoder = _build_mlp([x_dim, hidden_dim, hidden_dim])
        self.cross_attn = MultiHeadCrossAttention(hidden_dim, n_heads)
        self.norm = nn.LayerNorm(hidden_dim)

    def forward(
        self,
        x_context: torch.Tensor,  # [B, C, x_dim]
        y_context: torch.Tensor,  # [B, C, y_dim]
        x_target: torch.Tensor,   # [B, T, x_dim]
    ) -> torch.Tensor:
        # Encode context (x, y) pairs
        ctx = torch.cat([x_context, y_context], dim=-1)
        ctx_enc = self.context_encoder(ctx)  # [B, C, H]

        # Encode target x
        tgt_enc = self.target_encoder(x_target)  # [B, T, H]

        # Cross-attend from targets to context
        r = self.cross_attn(tgt_enc, ctx_enc, ctx_enc)  # [B, T, H]
        return self.norm(r + tgt_enc)


# ---------------------------------------------------------------------------
# Latent Encoder (stochastic path)
# ---------------------------------------------------------------------------

class LatentEncoder(nn.Module):
    """Encodes the context set into a global latent variable z ~ N(μ, σ²).
    Produces a single z per task (site/cohort)."""

    def __init__(self, x_dim: int, y_dim: int, hidden_dim: int, latent_dim: int) -> None:
        super().__init__()
        self.encoder = _build_mlp([x_dim + y_dim, hidden_dim, hidden_dim])
        self.self_attn = nn.MultiheadAttention(hidden_dim, num_heads=4, batch_first=True)
        self.mu_head = nn.Linear(hidden_dim, latent_dim)
        self.logvar_head = nn.Linear(hidden_dim, latent_dim)

    def forward(
        self,
        x: torch.Tensor,  # [B, N, x_dim]
        y: torch.Tensor,  # [B, N, y_dim]
    ) -> Normal:
        xy = torch.cat([x, y], dim=-1)
        h = self.encoder(xy)  # [B, N, H]
        h, _ = self.self_attn(h, h, h)  # [B, N, H]
        h = h.mean(dim=1)  # aggregate across set → [B, H]
        mu = self.mu_head(h)
        logvar = self.logvar_head(h)
        sigma = 0.1 + 0.9 * torch.sigmoid(logvar)  # bounded variance
        return Normal(mu, sigma)


# ---------------------------------------------------------------------------
# Decoder
# ---------------------------------------------------------------------------

class NPDecoder(nn.Module):
    """Decodes (deterministic_repr, latent_z, x_target) → (μ_y, σ_y)."""

    def __init__(
        self,
        x_dim: int,
        hidden_dim: int,
        latent_dim: int,
        y_dim: int,
    ) -> None:
        super().__init__()
        in_dim = x_dim + hidden_dim + latent_dim
        self.net = _build_mlp([in_dim, hidden_dim, hidden_dim, hidden_dim])
        self.mu_head = nn.Linear(hidden_dim, y_dim)
        self.logvar_head = nn.Linear(hidden_dim, y_dim)

    def forward(
        self,
        x_target: torch.Tensor,  # [B, T, x_dim]
        r: torch.Tensor,         # [B, T, hidden_dim] deterministic
        z: torch.Tensor,         # [B, latent_dim]
    ) -> Normal:
        T = x_target.shape[1]
        z_rep = z.unsqueeze(1).expand(-1, T, -1)  # [B, T, latent_dim]
        inp = torch.cat([x_target, r, z_rep], dim=-1)
        h = self.net(inp)
        mu = self.mu_head(h)
        logvar = self.logvar_head(h)
        sigma = 0.01 + F.softplus(logvar)
        return Normal(mu, sigma)


# ---------------------------------------------------------------------------
# Attentive Neural Process
# ---------------------------------------------------------------------------

class AttentiveNeuralProcess(nn.Module):
    """
    Full Attentive Neural Process for few-shot screening risk prediction.

    At meta-training time: trained across many sites with ELBO objective.
    At deployment to a new site: condition on the few available patients
    and instantly produce calibrated risk predictions with uncertainty.

    Components:
      • Deterministic path: cross-attention encoder → per-target repr
      • Latent path: self-attention encoder → global latent z
      • Decoder: combines both paths to predict (μ, σ)
    """

    def __init__(
        self,
        x_dim: int = 32,
        y_dim: int = 1,
        hidden_dim: int = 128,
        latent_dim: int = 64,
        n_attn_heads: int = 4,
    ) -> None:
        super().__init__()
        self.det_encoder = DeterministicEncoder(x_dim, y_dim, hidden_dim, n_attn_heads)
        self.lat_encoder = LatentEncoder(x_dim, y_dim, hidden_dim, latent_dim)
        self.decoder = NPDecoder(x_dim, hidden_dim, latent_dim, y_dim)
        self.x_dim = x_dim
        self.y_dim = y_dim

    def forward(
        self,
        x_context: torch.Tensor,
        y_context: torch.Tensor,
        x_target: torch.Tensor,
        y_target: Optional[torch.Tensor] = None,
    ) -> Dict[str, torch.Tensor]:
        """
        Training: pass y_target to compute ELBO.
        Inference: omit y_target to get predictive distribution.
        """
        # Deterministic path
        r = self.det_encoder(x_context, y_context, x_target)

        # Latent path — prior from context
        prior = self.lat_encoder(x_context, y_context)

        if y_target is not None:
            # Posterior from context + target (for KL)
            x_all = torch.cat([x_context, x_target], dim=1)
            y_all = torch.cat([y_context, y_target], dim=1)
            posterior = self.lat_encoder(x_all, y_all)
            z = posterior.rsample()  # reparametrised sample
        else:
            posterior = None
            z = prior.rsample()

        # Decode
        predictive = self.decoder(x_target, r, z)

        output = {
            "mu": predictive.loc,
            "sigma": predictive.scale,
        }

        if y_target is not None and posterior is not None:
            # ELBO = E_q[log p(y|x,z)] - KL(q(z|context,target) || p(z|context))
            log_likelihood = predictive.log_prob(y_target).sum(dim=-1).mean()
            kl = kl_divergence(posterior, prior).sum(dim=-1).mean()
            output["elbo"] = log_likelihood - kl
            output["log_likelihood"] = log_likelihood
            output["kl"] = kl

        return output

    @torch.no_grad()
    def predict(
        self,
        x_context: torch.Tensor,
        y_context: torch.Tensor,
        x_target: torch.Tensor,
        n_samples: int = 50,
    ) -> Dict[str, torch.Tensor]:
        """Posterior predictive with averaged uncertainty."""
        self.eval()
        r = self.det_encoder(x_context, y_context, x_target)
        prior = self.lat_encoder(x_context, y_context)

        mus, sigmas = [], []
        for _ in range(n_samples):
            z = prior.rsample()
            pred = self.decoder(x_target, r, z)
            mus.append(pred.loc)
            sigmas.append(pred.scale)

        all_mu = torch.stack(mus)       # [S, B, T, y_dim]
        all_sigma = torch.stack(sigmas)

        mean = all_mu.mean(dim=0)
        # Total variance = E[σ²] + Var[μ]
        aleatoric = (all_sigma ** 2).mean(dim=0)
        epistemic = all_mu.var(dim=0)
        total_var = aleatoric + epistemic

        return {
            "mean": mean,
            "std": total_var.sqrt(),
            "aleatoric_std": aleatoric.sqrt(),
            "epistemic_std": epistemic.sqrt(),
        }


# ---------------------------------------------------------------------------
# Meta-Training Loop Helper
# ---------------------------------------------------------------------------

class NPMetaTrainer:
    """Meta-training loop for the ANP across clinical sites."""

    def __init__(
        self,
        model: AttentiveNeuralProcess,
        lr: float = 3e-4,
        kl_weight: float = 1.0,
    ) -> None:
        self.model = model
        self.optimizer = torch.optim.AdamW(model.parameters(), lr=lr)
        self.kl_weight = kl_weight

    def train_step(
        self,
        x_context: torch.Tensor,
        y_context: torch.Tensor,
        x_target: torch.Tensor,
        y_target: torch.Tensor,
    ) -> Dict[str, float]:
        self.model.train()
        self.optimizer.zero_grad()

        out = self.model(x_context, y_context, x_target, y_target)
        loss = -(out["log_likelihood"] - self.kl_weight * out["kl"])
        loss.backward()

        nn.utils.clip_grad_norm_(self.model.parameters(), 1.0)
        self.optimizer.step()

        return {
            "loss": loss.item(),
            "nll": -out["log_likelihood"].item(),
            "kl": out["kl"].item(),
        }

    def meta_train_epoch(
        self,
        task_loader,
        max_context: int = 100,
    ) -> Dict[str, float]:
        """One meta-training epoch over a task distribution."""
        epoch_loss = 0.0
        n_tasks = 0

        for x_batch, y_batch in task_loader:
            # Random context/target split
            N = x_batch.shape[1]
            n_ctx = torch.randint(5, min(max_context, N - 5), (1,)).item()

            perm = torch.randperm(N)
            ctx_idx = perm[:n_ctx]
            tgt_idx = perm[n_ctx:]

            metrics = self.train_step(
                x_batch[:, ctx_idx],
                y_batch[:, ctx_idx],
                x_batch[:, tgt_idx],
                y_batch[:, tgt_idx],
            )
            epoch_loss += metrics["loss"]
            n_tasks += 1

        return {"avg_loss": epoch_loss / max(n_tasks, 1)}
