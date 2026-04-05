# made by murari ambati
"""Knowledge distillation for model compression and edge deployment."""

from .knowledge_distillation import (
    LightweightRiskModel,
    DistillationLoss,
    AttentionTransferLoss,
    ProgressiveDistiller,
    ModelCompressionReport,
)

__all__ = [
    "LightweightRiskModel",
    "DistillationLoss",
    "AttentionTransferLoss",
    "ProgressiveDistiller",
    "ModelCompressionReport",
]
