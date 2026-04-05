# made by murari ambati
"""Knowledge Distillation for edge deployment of screening models.

Compress large ensemble/multimodal models into lightweight student models
suitable for mobile devices, resource-limited clinics, and real-time inference.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any

import torch
import torch.nn as nn
import torch.nn.functional as F


class DistillationStrategy(str, Enum):
    LOGIT_MATCHING = "logit_matching"
    FEATURE_MATCHING = "feature_matching"
    ATTENTION_TRANSFER = "attention_transfer"
    PROGRESSIVE = "progressive"
    SELF_DISTILLATION = "self_distillation"


@dataclass
class DistillationConfig:
    temperature: float = 4.0
    alpha: float = 0.7  # weight for distillation vs hard-label loss
    strategy: DistillationStrategy = DistillationStrategy.LOGIT_MATCHING
    feature_layers: list[str] | None = None
    progressive_stages: int = 3


class LightweightRiskModel(nn.Module):
    """Compact student model for on-device risk prediction.

    ~100x smaller than the full multimodal model, operates on
    clinical tabular features only.
    """

    def __init__(self, input_dim: int = 32, hidden_dim: int = 64, n_outputs: int = 3):
        super().__init__()
        self.features = nn.Sequential(
            nn.Linear(input_dim, hidden_dim),
            nn.ReLU(inplace=True),
            nn.BatchNorm1d(hidden_dim),
            nn.Linear(hidden_dim, hidden_dim),
            nn.ReLU(inplace=True),
            nn.BatchNorm1d(hidden_dim),
        )
        self.risk_head = nn.Linear(hidden_dim, n_outputs)
        self.uncertainty_head = nn.Sequential(
            nn.Linear(hidden_dim, 16),
            nn.ReLU(inplace=True),
            nn.Linear(16, n_outputs),
            nn.Softplus(),
        )

    def forward(
        self, x: torch.Tensor, return_features: bool = False
    ) -> dict[str, torch.Tensor]:
        feats = self.features(x)
        risk = torch.sigmoid(self.risk_head(feats))
        unc = self.uncertainty_head(feats)
        result = {"risk": risk, "uncertainty": unc, "logits": self.risk_head(feats)}
        if return_features:
            result["features"] = feats
        return result


class DistillationLoss(nn.Module):
    """Knowledge distillation loss combining soft and hard targets."""

    def __init__(self, config: DistillationConfig):
        super().__init__()
        self.config = config

    def forward(
        self,
        student_logits: torch.Tensor,
        teacher_logits: torch.Tensor,
        hard_targets: torch.Tensor,
        student_features: torch.Tensor | None = None,
        teacher_features: torch.Tensor | None = None,
    ) -> dict[str, torch.Tensor]:
        T = self.config.temperature

        # Soft target loss (KL divergence at temperature T)
        student_soft = F.log_softmax(student_logits / T, dim=-1)
        teacher_soft = F.softmax(teacher_logits / T, dim=-1)
        distill_loss = F.kl_div(student_soft, teacher_soft, reduction="batchmean") * (T * T)

        # Hard target loss
        hard_loss = F.mse_loss(torch.sigmoid(student_logits), hard_targets)

        # Feature matching loss
        feat_loss = torch.tensor(0.0, device=student_logits.device)
        if (
            self.config.strategy == DistillationStrategy.FEATURE_MATCHING
            and student_features is not None
            and teacher_features is not None
        ):
            # Project if dimensions differ
            if student_features.shape != teacher_features.shape:
                proj = nn.Linear(
                    student_features.size(-1),
                    teacher_features.size(-1),
                    device=student_features.device,
                )
                student_features = proj(student_features)
            feat_loss = F.mse_loss(student_features, teacher_features.detach())

        alpha = self.config.alpha
        total = alpha * distill_loss + (1 - alpha) * hard_loss + 0.1 * feat_loss

        return {
            "total": total,
            "distillation": distill_loss,
            "hard_target": hard_loss,
            "feature_matching": feat_loss,
        }


class AttentionTransferLoss(nn.Module):
    """Transfer attention maps from teacher to student."""

    def __init__(self, p: int = 2):
        self.p = p

    def forward(
        self,
        student_attention: list[torch.Tensor],
        teacher_attention: list[torch.Tensor],
    ) -> torch.Tensor:
        loss = torch.tensor(0.0)
        for s_attn, t_attn in zip(student_attention, teacher_attention):
            s_norm = F.normalize(s_attn.pow(self.p).mean(dim=1).view(s_attn.size(0), -1))
            t_norm = F.normalize(t_attn.pow(self.p).mean(dim=1).view(t_attn.size(0), -1))
            loss = loss + (s_norm - t_norm).pow(2).mean()
        return loss


class ProgressiveDistiller:
    """Progressive knowledge distillation through intermediate models.

    Large Teacher -> Medium -> Small -> Tiny
    Each stage distills from the previous, gradually compressing.
    """

    def __init__(self, config: DistillationConfig):
        self.config = config
        self.stages: list[dict[str, Any]] = []

    def create_intermediate_models(
        self, teacher_dim: int, student_dim: int, n_outputs: int
    ) -> list[nn.Module]:
        n_stages = self.config.progressive_stages
        dims = [
            int(teacher_dim - i * (teacher_dim - student_dim) / n_stages)
            for i in range(n_stages + 1)
        ]

        models = []
        for dim in dims[1:]:
            model = LightweightRiskModel(
                input_dim=32,  # tabular features
                hidden_dim=dim,
                n_outputs=n_outputs,
            )
            models.append(model)

        return models

    def distill_stage(
        self,
        teacher: nn.Module,
        student: nn.Module,
        dataloader: Any,
        optimizer: torch.optim.Optimizer,
        n_epochs: int = 10,
    ) -> dict[str, float]:
        teacher.eval()
        loss_fn = DistillationLoss(self.config)
        metrics: dict[str, float] = {"avg_loss": 0.0, "epochs": n_epochs}

        for epoch in range(n_epochs):
            epoch_loss = 0.0
            n_batches = 0
            for batch in dataloader:
                features, targets = batch
                with torch.no_grad():
                    teacher_out = teacher(features)
                student_out = student(features, return_features=True)

                losses = loss_fn(
                    student_out["logits"],
                    teacher_out.get("logits", teacher_out.get("risk")),
                    targets,
                    student_out.get("features"),
                    teacher_out.get("features"),
                )

                optimizer.zero_grad()
                losses["total"].backward()
                optimizer.step()
                epoch_loss += losses["total"].item()
                n_batches += 1

            if n_batches > 0:
                metrics["avg_loss"] = epoch_loss / n_batches

        return metrics


@dataclass
class ModelCompressionReport:
    """Report comparing teacher and student model characteristics."""

    teacher_params: int
    student_params: int
    compression_ratio: float
    teacher_auc: float
    student_auc: float
    auc_retention: float  # student_auc / teacher_auc
    teacher_latency_ms: float
    student_latency_ms: float
    speedup: float
    teacher_size_mb: float
    student_size_mb: float

    @classmethod
    def from_models(
        cls,
        teacher: nn.Module,
        student: nn.Module,
        teacher_auc: float,
        student_auc: float,
        teacher_latency_ms: float = 0.0,
        student_latency_ms: float = 0.0,
    ) -> "ModelCompressionReport":
        t_params = sum(p.numel() for p in teacher.parameters())
        s_params = sum(p.numel() for p in student.parameters())
        t_size = t_params * 4 / (1024 * 1024)
        s_size = s_params * 4 / (1024 * 1024)

        return cls(
            teacher_params=t_params,
            student_params=s_params,
            compression_ratio=t_params / s_params if s_params > 0 else float("inf"),
            teacher_auc=teacher_auc,
            student_auc=student_auc,
            auc_retention=student_auc / teacher_auc if teacher_auc > 0 else 0,
            teacher_latency_ms=teacher_latency_ms,
            student_latency_ms=student_latency_ms,
            speedup=teacher_latency_ms / student_latency_ms if student_latency_ms > 0 else 0,
            teacher_size_mb=t_size,
            student_size_mb=s_size,
        )
