# made by murari ambati
"""BI-RADS density classifier from mammographic features/embeddings.

Predicts BI-RADS breast density categories (A through D) using ordinal
regression for proper handling of the ordered categorical nature.
"""

from __future__ import annotations

import torch
import torch.nn as nn


class DensityClassifier(nn.Module):
    """BI-RADS density classifier using ordinal regression.

    Uses the CORAL (Consistent Rank Logits) approach for proper ordinal
    classification, ensuring monotonic cumulative probabilities.
    """

    def __init__(
        self,
        input_dim: int = 512,
        hidden_dim: int = 128,
        num_classes: int = 4,   # A, B, C, D
        dropout: float = 0.2,
    ):
        super().__init__()
        self.num_classes = num_classes

        self.feature_extractor = nn.Sequential(
            nn.Linear(input_dim, hidden_dim),
            nn.BatchNorm1d(hidden_dim),
            nn.GELU(),
            nn.Dropout(dropout),
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.GELU(),
        )

        # Shared weights with class-specific biases for ordinal regression
        self.shared_fc = nn.Linear(hidden_dim // 2, 1, bias=False)
        self.class_biases = nn.Parameter(torch.zeros(num_classes - 1))

    def forward(self, x: torch.Tensor) -> dict[str, torch.Tensor]:
        """Predict density category with ordinal regression.

        Returns:
            Dict with:
            - density_probs: (batch, 4) category probabilities
            - density_class: (batch,) predicted category (0-3 → A-D)
            - cumulative_probs: (batch, 3) cumulative probabilities
        """
        h = self.feature_extractor(x)

        # CORAL: shared linear + class-specific biases
        logit = self.shared_fc(h)  # (batch, 1)
        cumulative_logits = logit + self.class_biases  # (batch, num_classes-1)
        cumulative_probs = torch.sigmoid(cumulative_logits)

        # Convert cumulative to category probabilities
        probs = torch.zeros(x.size(0), self.num_classes, device=x.device)
        probs[:, 0] = 1 - cumulative_probs[:, 0]
        for k in range(1, self.num_classes - 1):
            probs[:, k] = cumulative_probs[:, k - 1] - cumulative_probs[:, k]
        probs[:, -1] = cumulative_probs[:, -1]

        # Clamp to avoid numerical issues
        probs = probs.clamp(min=0.0)
        probs = probs / probs.sum(dim=-1, keepdim=True)

        return {
            "density_probs": probs,
            "density_class": probs.argmax(dim=-1),
            "cumulative_probs": cumulative_probs,
        }
