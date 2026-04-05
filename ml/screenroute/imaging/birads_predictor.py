# made by murari ambati
"""BI-RADS assessment predictor from imaging features.

Predicts BI-RADS assessment categories (0-6) from mammographic image
embeddings with uncertainty quantification.
"""

from __future__ import annotations

import torch
import torch.nn as nn


class BIRADSPredictor(nn.Module):
    """BI-RADS assessment category predictor.

    Categories:
        0 = Incomplete (need additional imaging)
        1 = Negative
        2 = Benign
        3 = Probably benign
        4 = Suspicious (4A, 4B, 4C sub-categories)
        5 = Highly suggestive of malignancy
        6 = Known biopsy-proven malignancy
    """

    CATEGORIES = {
        0: "Incomplete",
        1: "Negative",
        2: "Benign",
        3: "Probably Benign",
        4: "Suspicious",
        5: "Highly Suggestive",
        6: "Known Malignancy",
    }

    def __init__(
        self,
        input_dim: int = 512,
        hidden_dim: int = 256,
        num_classes: int = 7,
        dropout: float = 0.2,
        mc_dropout_samples: int = 20,
    ):
        super().__init__()
        self.num_classes = num_classes
        self.mc_dropout_samples = mc_dropout_samples

        self.classifier = nn.Sequential(
            nn.Linear(input_dim, hidden_dim),
            nn.BatchNorm1d(hidden_dim),
            nn.GELU(),
            nn.Dropout(dropout),
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.GELU(),
            nn.Dropout(dropout),
            nn.Linear(hidden_dim // 2, num_classes),
        )

        # Sub-category head for BI-RADS 4 (4A, 4B, 4C)
        self.birads4_subhead = nn.Sequential(
            nn.Linear(input_dim, 64),
            nn.GELU(),
            nn.Linear(64, 3),  # 4A, 4B, 4C
        )

    def forward(self, x: torch.Tensor) -> dict[str, torch.Tensor]:
        logits = self.classifier(x)
        probs = torch.softmax(logits, dim=-1)
        predicted = probs.argmax(dim=-1)

        # Sub-category for BI-RADS 4
        sub_logits = self.birads4_subhead(x)
        sub_probs = torch.softmax(sub_logits, dim=-1)

        return {
            "birads_logits": logits,
            "birads_probs": probs,
            "birads_predicted": predicted,
            "birads4_sub_probs": sub_probs,
        }

    def predict_with_uncertainty(self, x: torch.Tensor) -> dict[str, torch.Tensor]:
        """MC Dropout-based uncertainty estimation.

        Runs multiple forward passes with dropout enabled to estimate
        predictive uncertainty.
        """
        self.train()  # Enable dropout
        predictions = []
        for _ in range(self.mc_dropout_samples):
            with torch.no_grad():
                out = self.forward(x)
                predictions.append(out["birads_probs"])

        stacked = torch.stack(predictions, dim=0)  # (samples, batch, classes)
        mean_probs = stacked.mean(dim=0)
        std_probs = stacked.std(dim=0)

        # Predictive entropy as uncertainty measure
        entropy = -(mean_probs * (mean_probs + 1e-10).log()).sum(dim=-1)

        self.eval()
        return {
            "birads_probs": mean_probs,
            "birads_predicted": mean_probs.argmax(dim=-1),
            "uncertainty_std": std_probs,
            "predictive_entropy": entropy,
        }
