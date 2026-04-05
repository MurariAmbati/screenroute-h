# made by murari ambati
"""Continual Learning for evolving breast cancer screening models.

Handles model updates when new data arrives without catastrophic forgetting,
supporting evolving patient populations and guideline changes.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any

import torch
import torch.nn as nn
import torch.nn.functional as F


class ContinualStrategy(str, Enum):
    EWC = "ewc"  # Elastic Weight Consolidation
    SI = "si"  # Synaptic Intelligence
    REPLAY = "replay"  # Experience Replay
    GEM = "gem"  # Gradient Episodic Memory
    PROGRESSIVE = "progressive"  # Progressive Neural Networks
    DISTILLATION = "distillation"  # Learning without Forgetting


@dataclass
class TaskDescriptor:
    task_id: str
    name: str
    n_samples: int
    time_period: str
    population_shift: str
    feature_changes: list[str] = field(default_factory=list)


class ElasticWeightConsolidation:
    """EWC: penalize changes to parameters important for previous tasks.

    Uses the diagonal of the Fisher Information Matrix to measure
    parameter importance for previously learned tasks.
    """

    def __init__(self, model: nn.Module, ewc_lambda: float = 1000.0):
        self.model = model
        self.ewc_lambda = ewc_lambda
        self.fisher_matrices: list[dict[str, torch.Tensor]] = []
        self.optimal_params: list[dict[str, torch.Tensor]] = []

    def compute_fisher(
        self, dataloader: Any, n_samples: int = 200
    ) -> dict[str, torch.Tensor]:
        """Compute Fisher Information Matrix after training on a task."""
        fisher: dict[str, torch.Tensor] = {}
        for name, param in self.model.named_parameters():
            fisher[name] = torch.zeros_like(param)

        self.model.eval()
        count = 0
        for batch in dataloader:
            if count >= n_samples:
                break
            features, _ = batch
            output = self.model(features)
            logits = output.get("logits", output.get("risk"))

            # Use log-likelihood gradient
            log_probs = F.log_softmax(logits, dim=-1) if logits.dim() > 1 else logits
            loss = log_probs.mean()
            self.model.zero_grad()
            loss.backward()

            for name, param in self.model.named_parameters():
                if param.grad is not None:
                    fisher[name] += param.grad.data.pow(2)
            count += features.size(0)

        for name in fisher:
            fisher[name] /= max(count, 1)

        return fisher

    def register_task(self, dataloader: Any) -> None:
        """Register a completed task by storing Fisher and optimal params."""
        fisher = self.compute_fisher(dataloader)
        self.fisher_matrices.append(fisher)

        optimal = {}
        for name, param in self.model.named_parameters():
            optimal[name] = param.data.clone()
        self.optimal_params.append(optimal)

    def penalty(self) -> torch.Tensor:
        """Compute EWC regularization penalty."""
        loss = torch.tensor(0.0, device=next(self.model.parameters()).device)
        for fisher, optimal in zip(self.fisher_matrices, self.optimal_params):
            for name, param in self.model.named_parameters():
                if name in fisher:
                    loss += (fisher[name] * (param - optimal[name]).pow(2)).sum()
        return self.ewc_lambda * loss


class ExperienceReplayBuffer:
    """Stores representative samples from previous tasks for replay."""

    def __init__(self, capacity: int = 5000, seed: int = 42):
        self.capacity = capacity
        self.buffer: list[tuple[torch.Tensor, torch.Tensor]] = []
        self.task_boundaries: list[int] = [0]
        self.rng = torch.Generator()
        self.rng.manual_seed(seed)

    def add_task_samples(
        self,
        features: torch.Tensor,
        targets: torch.Tensor,
        n_samples: int | None = None,
    ) -> None:
        """Add representative samples from a completed task."""
        if n_samples is None:
            n_tasks = len(self.task_boundaries)
            n_samples = self.capacity // (n_tasks + 1)

        # Reservoir sampling for large datasets
        indices = torch.randperm(len(features), generator=self.rng)[:n_samples]
        for idx in indices:
            if len(self.buffer) >= self.capacity:
                # Replace oldest uniformly
                replace_idx = torch.randint(
                    0, len(self.buffer), (1,), generator=self.rng
                ).item()
                self.buffer[replace_idx] = (features[idx], targets[idx])
            else:
                self.buffer.append((features[idx], targets[idx]))

        self.task_boundaries.append(len(self.buffer))

    def sample_replay_batch(self, batch_size: int) -> tuple[torch.Tensor, torch.Tensor]:
        """Sample a batch from the replay buffer."""
        indices = torch.randint(0, len(self.buffer), (batch_size,), generator=self.rng)
        feats = torch.stack([self.buffer[i][0] for i in indices])
        tgts = torch.stack([self.buffer[i][1] for i in indices])
        return feats, tgts


class GradientEpisodicMemory:
    """GEM: constrain gradient updates to not increase loss on previous tasks."""

    def __init__(self, model: nn.Module, memory_size: int = 256):
        self.model = model
        self.memory_size = memory_size
        self.memories: list[tuple[torch.Tensor, torch.Tensor]] = []
        self.memory_gradients: list[torch.Tensor] = []

    def store_memory(self, features: torch.Tensor, targets: torch.Tensor) -> None:
        """Store memory samples from completed task."""
        indices = torch.randperm(len(features))[: self.memory_size]
        self.memories.append((features[indices], targets[indices]))

    def compute_memory_gradient(self, loss_fn: Any) -> None:
        """Compute and store reference gradients for previous tasks."""
        self.memory_gradients = []
        for mem_features, mem_targets in self.memories:
            self.model.zero_grad()
            output = self.model(mem_features)
            logits = output.get("logits", output.get("risk"))
            loss = loss_fn(logits, mem_targets)
            loss.backward()

            grad = torch.cat([
                p.grad.view(-1) for p in self.model.parameters()
                if p.grad is not None
            ])
            self.memory_gradients.append(grad.clone())

    def project_gradient(self) -> None:
        """Project current gradient to satisfy previous task constraints."""
        if not self.memory_gradients:
            return

        current_grad = torch.cat([
            p.grad.view(-1) for p in self.model.parameters()
            if p.grad is not None
        ])

        for mem_grad in self.memory_gradients:
            dot = torch.dot(current_grad, mem_grad)
            if dot < 0:
                # Project: remove component along memory gradient
                current_grad = current_grad - (dot / (mem_grad.norm() ** 2 + 1e-8)) * mem_grad

        # Write projected gradient back
        offset = 0
        for param in self.model.parameters():
            if param.grad is not None:
                numel = param.grad.numel()
                param.grad.data.copy_(current_grad[offset : offset + numel].view_as(param.grad))
                offset += numel


class ContinualLearningPipeline:
    """Orchestrates continual learning across evolving screening data."""

    def __init__(
        self,
        model: nn.Module,
        strategy: ContinualStrategy = ContinualStrategy.EWC,
        ewc_lambda: float = 1000.0,
        replay_capacity: int = 5000,
    ):
        self.model = model
        self.strategy = strategy
        self.tasks: list[TaskDescriptor] = []

        if strategy == ContinualStrategy.EWC:
            self.regularizer = ElasticWeightConsolidation(model, ewc_lambda)
        elif strategy == ContinualStrategy.REPLAY:
            self.replay_buffer = ExperienceReplayBuffer(replay_capacity)
        elif strategy == ContinualStrategy.GEM:
            self.gem = GradientEpisodicMemory(model)

    def complete_task(
        self,
        task: TaskDescriptor,
        dataloader: Any,
        features: torch.Tensor | None = None,
        targets: torch.Tensor | None = None,
    ) -> None:
        """Register a completed training task."""
        self.tasks.append(task)

        if self.strategy == ContinualStrategy.EWC:
            self.regularizer.register_task(dataloader)
        elif self.strategy == ContinualStrategy.REPLAY and features is not None and targets is not None:
            self.replay_buffer.add_task_samples(features, targets)
        elif self.strategy == ContinualStrategy.GEM and features is not None and targets is not None:
            self.gem.store_memory(features, targets)

    def get_regularization_loss(self) -> torch.Tensor:
        """Get continual learning regularization penalty."""
        if self.strategy == ContinualStrategy.EWC:
            return self.regularizer.penalty()
        return torch.tensor(0.0)

    def get_forgetting_metrics(
        self, task_aucs: dict[str, list[float]]
    ) -> dict[str, float]:
        """Compute forgetting metrics across tasks."""
        metrics: dict[str, float] = {}
        for task_id, aucs in task_aucs.items():
            if len(aucs) >= 2:
                best_past = max(aucs[:-1])
                current = aucs[-1]
                metrics[f"forgetting_{task_id}"] = best_past - current
                metrics[f"retention_{task_id}"] = current / best_past if best_past > 0 else 0

        all_forgettings = [v for k, v in metrics.items() if k.startswith("forgetting_")]
        if all_forgettings:
            metrics["average_forgetting"] = sum(all_forgettings) / len(all_forgettings)
            metrics["backward_transfer"] = -metrics["average_forgetting"]

        return metrics
