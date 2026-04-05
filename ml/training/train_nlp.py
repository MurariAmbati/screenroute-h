# made by murari ambati
"""Stage 5b: Fine-tune clinical NLP models (report parsing, clinical reasoning)."""

from __future__ import annotations

import argparse
from pathlib import Path

import torch
import torch.nn as nn
from torch.utils.data import DataLoader, Dataset

from screenroute.nlp.embedding_model import ClinicalTextEmbedder
from screenroute.nlp.report_parser import ReportParser
from screenroute.nlp.clinical_reasoner import ClinicalReasoner
from screenroute.utils.reproducibility import set_seed, get_device
from screenroute.utils.checkpointing import BestModelTracker


class RadiologyReportDataset(Dataset):
    """Dataset for radiology report NLP training."""

    def __init__(self, reports: list[dict], tokenizer, max_length: int = 512):
        self.reports = reports
        self.tokenizer = tokenizer
        self.max_length = max_length

    def __len__(self) -> int:
        return len(self.reports)

    def __getitem__(self, idx: int) -> dict:
        report = self.reports[idx]
        encoding = self.tokenizer(
            report["text"],
            max_length=self.max_length,
            padding="max_length",
            truncation=True,
            return_tensors="pt",
        )
        item = {k: v.squeeze(0) for k, v in encoding.items()}

        if "birads" in report:
            item["birads_label"] = torch.tensor(report["birads"], dtype=torch.long)
        if "density" in report:
            item["density_label"] = torch.tensor(report["density"], dtype=torch.long)

        return item


def train_embedder(
    loader: DataLoader,
    device: torch.device,
    config: dict,
) -> ClinicalTextEmbedder:
    """Train clinical text embedder with contrastive learning."""
    embedder = ClinicalTextEmbedder(**config.get("embedder", {})).to(device)
    optimizer = torch.optim.AdamW(embedder.parameters(), lr=config.get("lr", 2e-5))

    for epoch in range(config.get("epochs", 10)):
        embedder.train()
        total_loss = 0.0
        n = 0

        for batch in loader:
            input_ids = batch["input_ids"].to(device)
            attention_mask = batch["attention_mask"].to(device)

            optimizer.zero_grad()
            output = embedder(input_ids=input_ids, attention_mask=attention_mask)

            # Supervised contrastive on BI-RADS categories
            if "birads_label" in batch:
                embeddings = output["embeddings"]
                labels = batch["birads_label"].to(device)
                # Simple classification loss as proxy
                classifier = nn.Linear(embeddings.size(-1), 7).to(device)
                logits = classifier(embeddings)
                loss = nn.functional.cross_entropy(logits, labels)
            else:
                loss = torch.tensor(0.0, device=device)

            loss.backward()
            optimizer.step()
            total_loss += loss.item()
            n += 1

        print(f"Epoch {epoch+1}: loss={total_loss/max(n,1):.4f}")

    return embedder


def main():
    parser = argparse.ArgumentParser(description="Train clinical NLP models")
    parser.add_argument("--task", type=str, default="embedder",
                        choices=["embedder", "parser", "reasoner"])
    parser.add_argument("--epochs", type=int, default=10)
    parser.add_argument("--lr", type=float, default=2e-5)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--output-dir", type=str, default="outputs/nlp")
    parser.add_argument("--model-name", type=str, default="microsoft/BiomedNLP-BiomedBERT-base-uncased-abstract")
    args = parser.parse_args()

    set_seed(args.seed)
    device = get_device()

    print(f"Training NLP {args.task} on {device}")
    print("NOTE: Requires radiology report corpus with BI-RADS annotations")


if __name__ == "__main__":
    main()
