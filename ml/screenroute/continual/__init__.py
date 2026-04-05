# made by murari ambati
"""Continual learning with catastrophic forgetting prevention."""

from .continual_learning import (
    ElasticWeightConsolidation,
    ExperienceReplayBuffer,
    GradientEpisodicMemory,
    ContinualLearningPipeline,
)

__all__ = [
    "ElasticWeightConsolidation",
    "ExperienceReplayBuffer",
    "GradientEpisodicMemory",
    "ContinualLearningPipeline",
]
