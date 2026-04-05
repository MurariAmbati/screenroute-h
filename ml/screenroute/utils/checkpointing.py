# made by murari ambati
"""Model checkpointing utilities."""

from __future__ import annotations

import json
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any

import torch
import torch.nn as nn


@dataclass
class CheckpointMetadata:
    """Metadata stored alongside a checkpoint."""
    epoch: int
    step: int
    best_metric: float
    metric_name: str
    model_class: str
    config: dict[str, Any]


def save_checkpoint(
    model: nn.Module,
    optimizer: torch.optim.Optimizer,
    metadata: CheckpointMetadata,
    path: Path,
    scheduler: Any | None = None,
) -> None:
    """Save a training checkpoint."""
    path.parent.mkdir(parents=True, exist_ok=True)

    state = {
        "model_state_dict": model.state_dict(),
        "optimizer_state_dict": optimizer.state_dict(),
        "metadata": asdict(metadata),
    }
    if scheduler is not None:
        state["scheduler_state_dict"] = scheduler.state_dict()

    torch.save(state, path)

    # Save metadata as JSON for easy inspection
    meta_path = path.with_suffix(".json")
    with open(meta_path, "w") as f:
        json.dump(asdict(metadata), f, indent=2)


def load_checkpoint(
    path: Path,
    model: nn.Module,
    optimizer: torch.optim.Optimizer | None = None,
    scheduler: Any | None = None,
    map_location: str | torch.device = "cpu",
) -> CheckpointMetadata:
    """Load a training checkpoint.

    Returns:
        CheckpointMetadata from the saved checkpoint.
    """
    state = torch.load(path, map_location=map_location, weights_only=False)
    model.load_state_dict(state["model_state_dict"])

    if optimizer is not None and "optimizer_state_dict" in state:
        optimizer.load_state_dict(state["optimizer_state_dict"])

    if scheduler is not None and "scheduler_state_dict" in state:
        scheduler.load_state_dict(state["scheduler_state_dict"])

    return CheckpointMetadata(**state["metadata"])


class BestModelTracker:
    """Tracks the best model during training and saves checkpoints."""

    def __init__(
        self,
        save_dir: Path,
        metric_name: str = "val_auc",
        mode: str = "max",
        top_k: int = 3,
    ):
        self.save_dir = save_dir
        self.metric_name = metric_name
        self.mode = mode
        self.top_k = top_k
        self._best_scores: list[tuple[float, Path]] = []

    def update(
        self,
        model: nn.Module,
        optimizer: torch.optim.Optimizer,
        metric_value: float,
        epoch: int,
        step: int,
        config: dict[str, Any],
    ) -> bool:
        """Update tracker and save if this is a top-k model.

        Returns True if checkpoint was saved.
        """
        is_better = self._is_improvement(metric_value)

        if is_better or len(self._best_scores) < self.top_k:
            path = self.save_dir / f"checkpoint_epoch{epoch:04d}_{self.metric_name}_{metric_value:.4f}.pt"
            metadata = CheckpointMetadata(
                epoch=epoch,
                step=step,
                best_metric=metric_value,
                metric_name=self.metric_name,
                model_class=model.__class__.__name__,
                config=config,
            )
            save_checkpoint(model, optimizer, metadata, path)
            self._best_scores.append((metric_value, path))
            self._best_scores.sort(
                key=lambda x: x[0],
                reverse=(self.mode == "max"),
            )

            # Remove excess checkpoints
            while len(self._best_scores) > self.top_k:
                _, old_path = self._best_scores.pop()
                if old_path.exists():
                    old_path.unlink()
                json_path = old_path.with_suffix(".json")
                if json_path.exists():
                    json_path.unlink()

            return True
        return False

    def _is_improvement(self, value: float) -> bool:
        if not self._best_scores:
            return True
        best = self._best_scores[0][0]
        return value > best if self.mode == "max" else value < best

    @property
    def best_score(self) -> float | None:
        return self._best_scores[0][0] if self._best_scores else None

    @property
    def best_path(self) -> Path | None:
        return self._best_scores[0][1] if self._best_scores else None
