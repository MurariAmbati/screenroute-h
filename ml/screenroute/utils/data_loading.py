# made by murari ambati
"""Data loading utilities for screening datasets."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np
import torch
from torch.utils.data import Dataset, DataLoader


@dataclass
class ScreeningRecord:
    """A single screening record with all modalities."""
    patient_id: str
    demographics: dict[str, Any]
    risk_factors: dict[str, Any]
    screening_history: list[dict[str, Any]] = field(default_factory=list)
    imaging_path: str | None = None
    label: dict[str, Any] | None = None


class ScreeningDataset(Dataset):
    """PyTorch dataset for multi-modal screening data."""

    def __init__(
        self,
        records: list[ScreeningRecord],
        max_history_len: int = 20,
        include_imaging: bool = False,
    ):
        self.records = records
        self.max_history_len = max_history_len
        self.include_imaging = include_imaging

    def __len__(self) -> int:
        return len(self.records)

    def __getitem__(self, idx: int) -> dict[str, torch.Tensor]:
        record = self.records[idx]
        item: dict[str, torch.Tensor] = {}

        # Demographics + risk factors
        demo_values = list(record.demographics.values())
        risk_values = list(record.risk_factors.values())
        item["features"] = torch.tensor(
            [float(v) for v in demo_values + risk_values],
            dtype=torch.float32,
        )

        # Screening history (padded)
        history_features = []
        for ep in record.screening_history[-self.max_history_len:]:
            history_features.append(
                [float(v) for v in ep.values()]
            )
        if history_features:
            padded = self._pad_sequences(history_features, self.max_history_len)
            item["history"] = torch.tensor(padded, dtype=torch.float32)
            item["history_mask"] = torch.ones(min(len(history_features), self.max_history_len))
            if len(history_features) < self.max_history_len:
                item["history_mask"] = torch.cat([
                    item["history_mask"],
                    torch.zeros(self.max_history_len - len(history_features)),
                ])
        else:
            item["history"] = torch.zeros(self.max_history_len, 1)
            item["history_mask"] = torch.zeros(self.max_history_len)

        # Labels
        if record.label is not None:
            for key, value in record.label.items():
                item[f"label_{key}"] = torch.tensor(float(value), dtype=torch.float32)

        return item

    @staticmethod
    def _pad_sequences(seqs: list[list[float]], max_len: int) -> list[list[float]]:
        feat_dim = len(seqs[0])
        padded = seqs[:max_len]
        while len(padded) < max_len:
            padded.append([0.0] * feat_dim)
        return padded


def create_data_loaders(
    train_records: list[ScreeningRecord],
    val_records: list[ScreeningRecord],
    test_records: list[ScreeningRecord] | None = None,
    batch_size: int = 32,
    num_workers: int = 4,
) -> dict[str, DataLoader]:
    """Create train/val/test DataLoaders."""
    loaders: dict[str, DataLoader] = {
        "train": DataLoader(
            ScreeningDataset(train_records),
            batch_size=batch_size,
            shuffle=True,
            num_workers=num_workers,
            pin_memory=True,
        ),
        "val": DataLoader(
            ScreeningDataset(val_records),
            batch_size=batch_size,
            shuffle=False,
            num_workers=num_workers,
            pin_memory=True,
        ),
    }
    if test_records is not None:
        loaders["test"] = DataLoader(
            ScreeningDataset(test_records),
            batch_size=batch_size,
            shuffle=False,
            num_workers=num_workers,
            pin_memory=True,
        )
    return loaders
