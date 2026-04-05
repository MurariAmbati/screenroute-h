# made by murari ambati
"""Stage 2: Train imaging models (backbone, density, lesion detection, BI-RADS)."""

from __future__ import annotations

import argparse
from pathlib import Path

import torch
import torch.nn as nn
from torch.utils.data import DataLoader

from screenroute.imaging.backbone import MammogramBackbone
from screenroute.imaging.density_classifier import DensityClassifier
from screenroute.imaging.lesion_detector import LesionDetector
from screenroute.imaging.birads_predictor import BiRADSPredictor
from screenroute.imaging.multi_view_fusion import MultiViewFusion
from screenroute.utils.reproducibility import set_seed, get_device
from screenroute.utils.checkpointing import BestModelTracker


def build_imaging_model(task: str, config: dict) -> nn.Module:
    """Factory for imaging models."""
    if task == "backbone":
        return MammogramBackbone(**config.get("backbone", {}))
    elif task == "density":
        backbone = MammogramBackbone(**config.get("backbone", {}))
        return DensityClassifier(backbone=backbone, **config.get("density", {}))
    elif task == "detector":
        backbone = MammogramBackbone(**config.get("backbone", {}))
        return LesionDetector(backbone=backbone, **config.get("detector", {}))
    elif task == "birads":
        backbone = MammogramBackbone(**config.get("backbone", {}))
        return BiRADSPredictor(backbone=backbone, **config.get("birads", {}))
    elif task == "multiview":
        return MultiViewFusion(**config.get("multiview", {}))
    else:
        raise ValueError(f"Unknown imaging task: {task}")


def train_epoch(
    model: nn.Module,
    loader: DataLoader,
    optimizer: torch.optim.Optimizer,
    device: torch.device,
    task: str,
) -> float:
    model.train()
    total_loss = 0.0
    n = 0

    for batch in loader:
        images = batch["image"].to(device)
        optimizer.zero_grad()

        if task == "density":
            labels = batch["density"].to(device)
            output = model(images)
            loss = output.get("loss", nn.functional.cross_entropy(output["logits"], labels))
        elif task == "detector":
            targets = batch["targets"]
            output = model(images, targets)
            loss = sum(output.values()) if isinstance(output, dict) else output
        elif task == "birads":
            labels = batch["birads"].to(device)
            output = model(images)
            loss = nn.functional.cross_entropy(output["logits"], labels)
        else:
            output = model(images)
            loss = output.get("loss", torch.tensor(0.0, device=device))

        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0)
        optimizer.step()
        total_loss += loss.item()
        n += 1

    return total_loss / max(n, 1)


def main():
    parser = argparse.ArgumentParser(description="Train imaging models")
    parser.add_argument("--task", type=str, default="density",
                        choices=["backbone", "density", "detector", "birads", "multiview"])
    parser.add_argument("--epochs", type=int, default=50)
    parser.add_argument("--lr", type=float, default=1e-4)
    parser.add_argument("--batch-size", type=int, default=16)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--output-dir", type=str, default="outputs/imaging")
    parser.add_argument("--backbone-name", type=str, default="convnext_tiny")
    parser.add_argument("--pretrained", action="store_true", default=True)
    args = parser.parse_args()

    set_seed(args.seed)
    device = get_device()

    config = {
        "backbone": {"backbone_name": args.backbone_name, "pretrained": args.pretrained},
    }
    model = build_imaging_model(args.task, config).to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=1e-5)

    print(f"Training imaging {args.task} on {device}")
    print(f"Parameters: {sum(p.numel() for p in model.parameters()):,}")
    print("NOTE: Provide actual DataLoaders from EMBED/VinDr-Mammo datasets")


if __name__ == "__main__":
    main()
