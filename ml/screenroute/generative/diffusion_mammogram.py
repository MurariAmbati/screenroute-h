# made by murari ambati
"""Diffusion Model for Synthetic Mammogram Generation.

Denoising Diffusion Probabilistic Model (DDPM) for generating
privacy-preserving synthetic mammography images for training augmentation.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import torch
import torch.nn as nn
import torch.nn.functional as F


@dataclass
class DiffusionConfig:
    image_size: int = 256
    in_channels: int = 1  # grayscale mammogram
    model_channels: int = 64
    n_timesteps: int = 1000
    beta_start: float = 1e-4
    beta_end: float = 0.02
    schedule: str = "cosine"


def cosine_beta_schedule(timesteps: int, s: float = 0.008) -> torch.Tensor:
    steps = timesteps + 1
    x = torch.linspace(0, timesteps, steps)
    alphas_cumprod = torch.cos(((x / timesteps) + s) / (1 + s) * math.pi * 0.5) ** 2
    alphas_cumprod = alphas_cumprod / alphas_cumprod[0]
    betas = 1 - (alphas_cumprod[1:] / alphas_cumprod[:-1])
    return torch.clip(betas, 0.0001, 0.999)


def linear_beta_schedule(timesteps: int, start: float = 1e-4, end: float = 0.02) -> torch.Tensor:
    return torch.linspace(start, end, timesteps)


class SinusoidalPositionEmbedding(nn.Module):
    def __init__(self, dim: int):
        super().__init__()
        self.dim = dim

    def forward(self, t: torch.Tensor) -> torch.Tensor:
        device = t.device
        half_dim = self.dim // 2
        emb = math.log(10000) / (half_dim - 1)
        emb = torch.exp(torch.arange(half_dim, device=device) * -emb)
        emb = t[:, None].float() * emb[None, :]
        return torch.cat([emb.sin(), emb.cos()], dim=-1)


class ResBlock(nn.Module):
    def __init__(self, in_ch: int, out_ch: int, time_dim: int, dropout: float = 0.1):
        super().__init__()
        self.conv1 = nn.Sequential(
            nn.GroupNorm(8, in_ch),
            nn.SiLU(),
            nn.Conv2d(in_ch, out_ch, 3, padding=1),
        )
        self.time_proj = nn.Sequential(nn.SiLU(), nn.Linear(time_dim, out_ch))
        self.conv2 = nn.Sequential(
            nn.GroupNorm(8, out_ch),
            nn.SiLU(),
            nn.Dropout(dropout),
            nn.Conv2d(out_ch, out_ch, 3, padding=1),
        )
        self.skip = nn.Conv2d(in_ch, out_ch, 1) if in_ch != out_ch else nn.Identity()

    def forward(self, x: torch.Tensor, t_emb: torch.Tensor) -> torch.Tensor:
        h = self.conv1(x)
        h = h + self.time_proj(t_emb)[:, :, None, None]
        h = self.conv2(h)
        return h + self.skip(x)


class AttentionBlock(nn.Module):
    def __init__(self, channels: int, n_heads: int = 4):
        super().__init__()
        self.norm = nn.GroupNorm(8, channels)
        self.attn = nn.MultiheadAttention(channels, n_heads, batch_first=True)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        B, C, H, W = x.shape
        h = self.norm(x).view(B, C, H * W).transpose(1, 2)
        h, _ = self.attn(h, h, h)
        return x + h.transpose(1, 2).view(B, C, H, W)


class ConditionalEmbedding(nn.Module):
    """Condition on clinical attributes (density, age, risk category)."""

    def __init__(self, n_classes: int, embed_dim: int):
        super().__init__()
        self.embed = nn.Embedding(n_classes, embed_dim)
        self.proj = nn.Sequential(nn.SiLU(), nn.Linear(embed_dim, embed_dim))

    def forward(self, labels: torch.Tensor) -> torch.Tensor:
        return self.proj(self.embed(labels))


class MammogramUNet(nn.Module):
    """U-Net backbone for the diffusion model noise predictor."""

    def __init__(self, config: DiffusionConfig):
        super().__init__()
        C = config.model_channels
        time_dim = C * 4

        self.time_embed = nn.Sequential(
            SinusoidalPositionEmbedding(C),
            nn.Linear(C, time_dim),
            nn.GELU(),
            nn.Linear(time_dim, time_dim),
        )

        # Condition embeddings (density: 4 classes, risk: 5 categories)
        self.density_embed = ConditionalEmbedding(4, time_dim)
        self.risk_embed = ConditionalEmbedding(5, time_dim)

        # Encoder
        self.enc1 = nn.Conv2d(config.in_channels, C, 3, padding=1)
        self.enc2 = ResBlock(C, C * 2, time_dim)
        self.enc3 = ResBlock(C * 2, C * 4, time_dim)
        self.attn_enc = AttentionBlock(C * 4)
        self.enc4 = ResBlock(C * 4, C * 8, time_dim)

        self.down1 = nn.Conv2d(C, C, 4, stride=2, padding=1)
        self.down2 = nn.Conv2d(C * 2, C * 2, 4, stride=2, padding=1)
        self.down3 = nn.Conv2d(C * 4, C * 4, 4, stride=2, padding=1)

        # Bottleneck
        self.mid1 = ResBlock(C * 8, C * 8, time_dim)
        self.mid_attn = AttentionBlock(C * 8)
        self.mid2 = ResBlock(C * 8, C * 8, time_dim)

        # Decoder
        self.up3 = nn.ConvTranspose2d(C * 8, C * 4, 4, stride=2, padding=1)
        self.dec3 = ResBlock(C * 8, C * 4, time_dim)
        self.attn_dec = AttentionBlock(C * 4)
        self.up2 = nn.ConvTranspose2d(C * 4, C * 2, 4, stride=2, padding=1)
        self.dec2 = ResBlock(C * 4, C * 2, time_dim)
        self.up1 = nn.ConvTranspose2d(C * 2, C, 4, stride=2, padding=1)
        self.dec1 = ResBlock(C * 2, C, time_dim)

        self.out = nn.Sequential(
            nn.GroupNorm(8, C),
            nn.SiLU(),
            nn.Conv2d(C, config.in_channels, 1),
        )

    def forward(
        self,
        x: torch.Tensor,
        t: torch.Tensor,
        density_label: torch.Tensor | None = None,
        risk_label: torch.Tensor | None = None,
    ) -> torch.Tensor:
        t_emb = self.time_embed(t)
        if density_label is not None:
            t_emb = t_emb + self.density_embed(density_label)
        if risk_label is not None:
            t_emb = t_emb + self.risk_embed(risk_label)

        # Encoder
        h1 = self.enc1(x)
        h2 = self.enc2(self.down1(h1), t_emb)
        h3 = self.attn_enc(self.enc3(self.down2(h2), t_emb))
        h4 = self.enc4(self.down3(h3), t_emb)

        # Bottleneck
        h = self.mid1(h4, t_emb)
        h = self.mid_attn(h)
        h = self.mid2(h, t_emb)

        # Decoder with skip connections
        h = self.dec3(torch.cat([self.up3(h), h3], dim=1), t_emb)
        h = self.attn_dec(h)
        h = self.dec2(torch.cat([self.up2(h), h2], dim=1), t_emb)
        h = self.dec1(torch.cat([self.up1(h), h1], dim=1), t_emb)

        return self.out(h)


class MammogramDDPM:
    """DDPM for generating synthetic mammograms."""

    def __init__(self, config: DiffusionConfig, device: str = "cpu"):
        self.config = config
        self.device = torch.device(device)

        if config.schedule == "cosine":
            self.betas = cosine_beta_schedule(config.n_timesteps).to(self.device)
        else:
            self.betas = linear_beta_schedule(
                config.n_timesteps, config.beta_start, config.beta_end
            ).to(self.device)

        self.alphas = 1.0 - self.betas
        self.alphas_cumprod = torch.cumprod(self.alphas, dim=0)
        self.sqrt_alphas_cumprod = torch.sqrt(self.alphas_cumprod)
        self.sqrt_one_minus_alphas_cumprod = torch.sqrt(1.0 - self.alphas_cumprod)
        self.posterior_variance = (
            self.betas * (1.0 - F.pad(self.alphas_cumprod[:-1], (1, 0), value=1.0))
            / (1.0 - self.alphas_cumprod)
        )

        self.model = MammogramUNet(config).to(self.device)

    def q_sample(
        self, x0: torch.Tensor, t: torch.Tensor, noise: torch.Tensor | None = None
    ) -> torch.Tensor:
        """Forward diffusion: add noise to x0 at timestep t."""
        if noise is None:
            noise = torch.randn_like(x0)
        sqrt_alpha = self.sqrt_alphas_cumprod[t][:, None, None, None]
        sqrt_one_minus = self.sqrt_one_minus_alphas_cumprod[t][:, None, None, None]
        return sqrt_alpha * x0 + sqrt_one_minus * noise

    def training_loss(
        self,
        x0: torch.Tensor,
        density_label: torch.Tensor | None = None,
        risk_label: torch.Tensor | None = None,
    ) -> torch.Tensor:
        """Compute simplified training loss (predict noise)."""
        B = x0.size(0)
        t = torch.randint(0, self.config.n_timesteps, (B,), device=self.device)
        noise = torch.randn_like(x0)
        x_noisy = self.q_sample(x0, t, noise)
        predicted_noise = self.model(x_noisy, t, density_label, risk_label)
        return F.mse_loss(predicted_noise, noise)

    @torch.no_grad()
    def sample(
        self,
        batch_size: int = 1,
        density_label: torch.Tensor | None = None,
        risk_label: torch.Tensor | None = None,
    ) -> torch.Tensor:
        """Generate synthetic mammograms via reverse diffusion."""
        shape = (batch_size, self.config.in_channels, self.config.image_size, self.config.image_size)
        x = torch.randn(shape, device=self.device)

        for t in reversed(range(self.config.n_timesteps)):
            t_batch = torch.full((batch_size,), t, device=self.device, dtype=torch.long)
            predicted_noise = self.model(x, t_batch, density_label, risk_label)

            alpha = self.alphas[t]
            alpha_cumprod = self.alphas_cumprod[t]
            beta = self.betas[t]

            mean = (1 / torch.sqrt(alpha)) * (
                x - (beta / torch.sqrt(1 - alpha_cumprod)) * predicted_noise
            )

            if t > 0:
                noise = torch.randn_like(x)
                sigma = torch.sqrt(self.posterior_variance[t])
                x = mean + sigma * noise
            else:
                x = mean

        return x.clamp(-1, 1)
