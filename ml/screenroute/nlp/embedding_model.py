# made by murari ambati
"""Clinical text embedding model.

Generates dense vector representations of radiology reports and clinical
notes for similarity search and downstream classification.
"""

from __future__ import annotations

import torch
import torch.nn as nn


class ClinicalTextEmbedder(nn.Module):
    """Bi-encoder for clinical text embedding.

    Uses a pretrained biomedical language model (BioGPT, PubMedBERT)
    as the backbone with a projection head for fixed-size embeddings.
    """

    def __init__(
        self,
        model_name: str = "microsoft/BiomedNLP-BiomedBERT-base-uncased-abstract",
        embedding_dim: int = 256,
        freeze_backbone: bool = True,
    ):
        super().__init__()
        self.model_name = model_name
        self.embedding_dim = embedding_dim
        self._backbone = None
        self._tokenizer = None
        self.freeze_backbone = freeze_backbone

        # Projection head (initialized with correct input dim after backbone loads)
        self.projection = nn.Sequential(
            nn.Linear(768, embedding_dim),  # Assuming 768-dim backbone
            nn.LayerNorm(embedding_dim),
            nn.GELU(),
            nn.Linear(embedding_dim, embedding_dim),
        )

    def _ensure_loaded(self) -> None:
        if self._backbone is not None:
            return
        try:
            from transformers import AutoModel, AutoTokenizer
            self._tokenizer = AutoTokenizer.from_pretrained(self.model_name)
            self._backbone = AutoModel.from_pretrained(self.model_name)
            if self.freeze_backbone:
                for param in self._backbone.parameters():
                    param.requires_grad = False
        except ImportError:
            raise ImportError("transformers is required for ClinicalTextEmbedder")

    def encode_text(self, texts: list[str]) -> torch.Tensor:
        """Encode a list of clinical text strings into embeddings.

        Returns:
            (N, embedding_dim) tensor of text embeddings.
        """
        self._ensure_loaded()
        inputs = self._tokenizer(
            texts, padding=True, truncation=True, max_length=512, return_tensors="pt"
        )
        device = next(self.projection.parameters()).device
        inputs = {k: v.to(device) for k, v in inputs.items()}

        with torch.no_grad():
            outputs = self._backbone(**inputs)

        # Use CLS token representation
        cls_embeddings = outputs.last_hidden_state[:, 0, :]
        return self.projection(cls_embeddings)

    def forward(self, input_ids: torch.Tensor, attention_mask: torch.Tensor) -> torch.Tensor:
        """Forward pass for training with pre-tokenized inputs."""
        self._ensure_loaded()
        outputs = self._backbone(input_ids=input_ids, attention_mask=attention_mask)
        cls_embeddings = outputs.last_hidden_state[:, 0, :]
        return self.projection(cls_embeddings)
