# made by murari ambati
"""
Liquid Biopsy & Circulating Tumor DNA (ctDNA) Integration.

Integrates cell-free DNA (cfDNA) and circulating tumor DNA (ctDNA)
analysis into ScreenRoute's multi-modal screening framework for
ultra-early cancer detection and minimal residual disease monitoring.

Novel contribution: First breast cancer screening system to combine
liquid biopsy signals (ctDNA methylation, fragmentomics, copy number)
with imaging and clinical data in a unified POMDP framework,
enabling truly multi-modal screening policy decisions.

Biomarkers integrated:
    1. ctDNA mutation detection (tumor-specific SNVs)
    2. Methylation patterns (CpG island hypermethylation)
    3. Fragmentomics (cfDNA fragment length distributions)
    4. Copy number alterations (shallow WGS)
    5. Nucleosome positioning (chromatin accessibility)
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

import torch
import torch.nn as nn
import torch.nn.functional as F


# ---------------------------------------------------------------------------
# 1. Liquid Biopsy Data Types
# ---------------------------------------------------------------------------

class BiomarkerType(str, Enum):
    CTDNA_MUTATIONS = "ctdna_mutations"
    METHYLATION = "methylation"
    FRAGMENTOMICS = "fragmentomics"
    COPY_NUMBER = "copy_number"
    NUCLEOSOME = "nucleosome_positioning"
    PROTEIN_MARKERS = "protein_markers"


@dataclass
class LiquidBiopsySample:
    """Raw liquid biopsy data for a patient."""
    patient_id: str
    sample_date: str
    cfDNA_concentration_ng_ml: float
    tumor_fraction: float | None  # Estimated ctDNA fraction
    mutation_vaf: dict[str, float]  # Variant allele frequencies
    methylation_beta: torch.Tensor | None  # (n_cpg_sites,)
    fragment_lengths: torch.Tensor | None  # (n_fragments,)
    copy_number_ratios: torch.Tensor | None  # (n_bins,)
    quality_score: float


@dataclass
class LiquidBiopsyResult:
    """Processed liquid biopsy predictions."""
    cancer_detection_score: float    # 0-1 probability
    cancer_origin_probs: dict[str, float]  # Tissue of origin
    tumor_fraction_estimate: float
    minimal_residual_disease: bool
    molecular_subtype: str
    confidence: float
    contributing_biomarkers: dict[str, float]  # Feature importance


# ---------------------------------------------------------------------------
# 2. Fragmentomics Analyzer
# ---------------------------------------------------------------------------

class FragmentomicsAnalyzer(nn.Module):
    """
    Analyze cfDNA fragment length distributions for cancer detection.

    Cancer cells release cfDNA with altered nucleosome positioning,
    producing characteristic fragment length patterns:
    - Healthy: sharp peak at ~167bp (mono-nucleosomal)
    - Cancer: shifted distribution, shorter fragments, altered ratios

    This module learns the discriminative fragment length features
    directly from raw length distributions.
    """

    def __init__(
        self,
        max_length: int = 500,
        embed_dim: int = 64,
    ) -> None:
        super().__init__()
        self.max_length = max_length

        # 1D CNN over fragment length histogram
        self.conv = nn.Sequential(
            nn.Conv1d(1, 16, kernel_size=7, padding=3),
            nn.BatchNorm1d(16),
            nn.ReLU(),
            nn.Conv1d(16, 32, kernel_size=5, padding=2),
            nn.BatchNorm1d(32),
            nn.ReLU(),
            nn.AdaptiveAvgPool1d(32),
            nn.Conv1d(32, 64, kernel_size=3, padding=1),
            nn.ReLU(),
            nn.AdaptiveAvgPool1d(8),
        )

        self.proj = nn.Linear(64 * 8, embed_dim)

        # Fragment ratio features (biologically motivated)
        self.ratio_net = nn.Sequential(
            nn.Linear(6, 32),
            nn.ReLU(),
            nn.Linear(32, embed_dim),
        )

        self.fusion = nn.Linear(2 * embed_dim, embed_dim)

    def _compute_ratios(self, histogram: torch.Tensor) -> torch.Tensor:
        """Compute biologically meaningful fragment length ratios."""
        B = histogram.shape[0]
        ratios = torch.zeros(B, 6, device=histogram.device)

        # Short/long ratio (<150bp / >250bp)
        short = histogram[:, :150].sum(dim=-1)
        long_ = histogram[:, 250:].sum(dim=-1) + 1e-8
        ratios[:, 0] = short / long_

        # Mono-nucleosomal peak ratio (160-180bp / total)
        mono = histogram[:, 160:180].sum(dim=-1)
        total = histogram.sum(dim=-1) + 1e-8
        ratios[:, 1] = mono / total

        # Di-nucleosomal ratio (300-340bp / total)
        di = histogram[:, 300:min(340, histogram.shape[-1])].sum(dim=-1)
        ratios[:, 2] = di / total

        # Motif-proximal ratio (10bp periodicity indicator)
        if histogram.shape[-1] > 20:
            periodicity = torch.fft.rfft(histogram[:, :200].float(), dim=-1).abs()
            if periodicity.shape[-1] > 10:
                ratios[:, 3] = periodicity[:, 10] / (periodicity[:, 1:].mean(dim=-1) + 1e-8)

        # Width of mono-nucleosomal peak
        peak_region = histogram[:, 140:200]
        if peak_region.shape[-1] > 0:
            peak_max = peak_region.max(dim=-1).values + 1e-8
            half_max = peak_max / 2
            above_half = (peak_region > half_max.unsqueeze(-1)).float().sum(dim=-1)
            ratios[:, 4] = above_half

        # Entropy of distribution
        probs = histogram / (total.unsqueeze(-1) + 1e-8)
        entropy = -(probs * torch.log(probs + 1e-8)).sum(dim=-1)
        ratios[:, 5] = entropy

        return ratios

    def forward(self, fragment_histogram: torch.Tensor) -> torch.Tensor:
        """
        Process fragment length histogram.

        Args:
            fragment_histogram: (B, max_length) histogram of fragment counts

        Returns:
            Fragment features (B, embed_dim)
        """
        # CNN features
        x = fragment_histogram.unsqueeze(1)  # (B, 1, L)
        conv_out = self.conv(x).flatten(1)
        conv_emb = self.proj(conv_out)

        # Ratio features
        ratios = self._compute_ratios(fragment_histogram)
        ratio_emb = self.ratio_net(ratios)

        # Fuse
        combined = torch.cat([conv_emb, ratio_emb], dim=-1)
        return self.fusion(combined)


# ---------------------------------------------------------------------------
# 3. Methylation Pattern Analyzer
# ---------------------------------------------------------------------------

class MethylationAnalyzer(nn.Module):
    """
    Analyze DNA methylation patterns for cancer detection & tissue of origin.

    Cancer-specific methylation changes:
    - Global hypomethylation
    - CpG island hypermethylation (tumor suppressor silencing)
    - Tissue-specific methylation patterns → cancer of origin

    Uses attention over CpG sites to identify the most informative
    methylation markers for breast cancer detection.
    """

    def __init__(
        self,
        n_cpg_sites: int = 1000,
        embed_dim: int = 64,
        n_heads: int = 4,
    ) -> None:
        super().__init__()
        self.n_cpg_sites = n_cpg_sites

        # Site embedding (learned CpG site importance)
        self.site_embedding = nn.Embedding(n_cpg_sites, embed_dim)

        # Methylation value projection
        self.value_proj = nn.Linear(1, embed_dim)

        # Self-attention over CpG sites
        self.attention = nn.MultiheadAttention(
            embed_dim, n_heads, batch_first=True, dropout=0.1,
        )
        self.norm = nn.LayerNorm(embed_dim)

        # Output
        self.pool = nn.AdaptiveAvgPool1d(1)
        self.output = nn.Linear(embed_dim, embed_dim)

    def forward(self, methylation_beta: torch.Tensor) -> torch.Tensor:
        """
        Process methylation beta values.

        Args:
            methylation_beta: (B, n_cpg_sites) beta values ∈ [0, 1]

        Returns:
            Methylation features (B, embed_dim)
        """
        B, N = methylation_beta.shape

        # Get site embeddings
        site_ids = torch.arange(N, device=methylation_beta.device)
        site_emb = self.site_embedding(site_ids).unsqueeze(0).expand(B, -1, -1)

        # Project methylation values
        beta_emb = self.value_proj(methylation_beta.unsqueeze(-1))

        # Combine
        x = site_emb + beta_emb

        # Self-attention
        attn_out, _ = self.attention(x, x, x)
        x = self.norm(x + attn_out)

        # Pool
        pooled = self.pool(x.permute(0, 2, 1)).squeeze(-1)
        return self.output(pooled)


# ---------------------------------------------------------------------------
# 4. Multi-Modal Liquid Biopsy Fusion
# ---------------------------------------------------------------------------

class LiquidBiopsyFusionModel(nn.Module):
    """
    Multi-modal fusion of liquid biopsy biomarkers for breast cancer detection.

    Combines fragmentomics, methylation, mutation VAF, and copy number
    into a unified cancer detection score with tissue of origin prediction.
    """

    def __init__(
        self,
        fragment_dim: int = 64,
        methylation_dim: int = 64,
        mutation_dim: int = 32,
        copy_number_dim: int = 32,
        n_cancer_types: int = 4,  # DCIS, IDC, ILC, Other
    ) -> None:
        super().__init__()

        self.fragmentomics = FragmentomicsAnalyzer(embed_dim=fragment_dim)
        self.methylation = MethylationAnalyzer(embed_dim=methylation_dim)

        # Mutation VAF encoder
        self.mutation_encoder = nn.Sequential(
            nn.Linear(50, 64),  # Top 50 mutation VAFs
            nn.ReLU(),
            nn.Linear(64, mutation_dim),
        )

        # Copy number encoder
        self.cn_encoder = nn.Sequential(
            nn.Linear(100, 64),  # 100 genomic bins
            nn.ReLU(),
            nn.Linear(64, copy_number_dim),
        )

        total_dim = fragment_dim + methylation_dim + mutation_dim + copy_number_dim

        # Cross-modal attention
        self.cross_attention = nn.MultiheadAttention(
            total_dim, num_heads=4, batch_first=True,
        )

        # Detection head
        self.detection_head = nn.Sequential(
            nn.Linear(total_dim, 128),
            nn.LayerNorm(128),
            nn.GELU(),
            nn.Dropout(0.15),
            nn.Linear(128, 1),
            nn.Sigmoid(),
        )

        # Cancer subtype head
        self.subtype_head = nn.Sequential(
            nn.Linear(total_dim, 64),
            nn.GELU(),
            nn.Linear(64, n_cancer_types),
        )

        # Tumor fraction estimator
        self.tf_head = nn.Sequential(
            nn.Linear(total_dim, 32),
            nn.ReLU(),
            nn.Linear(32, 1),
            nn.Sigmoid(),
        )

        # Uncertainty estimator
        self.uncertainty_head = nn.Sequential(
            nn.Linear(total_dim, 32),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(32, 1),
            nn.Softplus(),
        )

    def forward(
        self,
        fragment_histogram: torch.Tensor,
        methylation_beta: torch.Tensor,
        mutation_vafs: torch.Tensor,
        copy_number: torch.Tensor,
    ) -> dict[str, torch.Tensor]:
        """
        Multi-modal liquid biopsy analysis.

        Returns:
            Dict with detection_score, subtype_logits, tumor_fraction, uncertainty
        """
        # Encode each modality
        frag_emb = self.fragmentomics(fragment_histogram)
        meth_emb = self.methylation(methylation_beta)
        mut_emb = self.mutation_encoder(mutation_vafs)
        cn_emb = self.cn_encoder(copy_number)

        # Concatenate modalities
        fused = torch.cat([frag_emb, meth_emb, mut_emb, cn_emb], dim=-1)

        # Self-attention for cross-modal interactions
        fused_seq = fused.unsqueeze(1)  # (B, 1, D)
        attn_out, _ = self.cross_attention(fused_seq, fused_seq, fused_seq)
        fused = (fused_seq + attn_out).squeeze(1)

        return {
            "detection_score": self.detection_head(fused).squeeze(-1),
            "subtype_logits": self.subtype_head(fused),
            "tumor_fraction": self.tf_head(fused).squeeze(-1),
            "uncertainty": self.uncertainty_head(fused).squeeze(-1),
            "embedding": fused,
        }


# ---------------------------------------------------------------------------
# 5. Longitudinal ctDNA Monitoring
# ---------------------------------------------------------------------------

class LongitudinalCtDNAMonitor(nn.Module):
    """
    Track ctDNA dynamics over time for:
    - Early recurrence detection (rising ctDNA = relapse)
    - Treatment response monitoring (falling ctDNA = response)
    - Minimal Residual Disease (MRD) detection

    Uses a temporal transformer to model ctDNA trajectory
    and predict future cancer state.
    """

    def __init__(
        self,
        feature_dim: int = 192,
        n_timepoints: int = 12,
        n_heads: int = 4,
    ) -> None:
        super().__init__()

        self.temporal_embedding = nn.Embedding(n_timepoints, feature_dim)

        self.temporal_transformer = nn.TransformerEncoder(
            nn.TransformerEncoderLayer(
                d_model=feature_dim,
                nhead=n_heads,
                dim_feedforward=256,
                dropout=0.1,
                batch_first=True,
            ),
            num_layers=3,
        )

        # Trend detector
        self.trend_head = nn.Sequential(
            nn.Linear(feature_dim, 64),
            nn.ReLU(),
            nn.Linear(64, 3),  # Decreasing, Stable, Increasing
        )

        # MRD detector
        self.mrd_head = nn.Sequential(
            nn.Linear(feature_dim, 32),
            nn.ReLU(),
            nn.Linear(32, 1),
            nn.Sigmoid(),
        )

        # Time-to-event predictor
        self.tte_head = nn.Sequential(
            nn.Linear(feature_dim, 64),
            nn.ReLU(),
            nn.Linear(64, 1),
            nn.Softplus(),
        )

    def forward(
        self,
        ctdna_series: torch.Tensor,
        time_indices: torch.Tensor,
    ) -> dict[str, torch.Tensor]:
        """
        Analyze longitudinal ctDNA trajectory.

        Args:
            ctdna_series: (B, T, feature_dim) ctDNA features over time
            time_indices: (B, T) time point indices

        Returns:
            Dict with trend, mrd_probability, time_to_event
        """
        B, T, D = ctdna_series.shape

        # Add temporal encoding
        time_emb = self.temporal_embedding(time_indices.long())
        x = ctdna_series + time_emb

        # Causal mask for temporal attention
        causal_mask = torch.triu(
            torch.ones(T, T, device=x.device) * float("-inf"), diagonal=1
        )

        # Temporal transformer
        temporal_out = self.temporal_transformer(x, mask=causal_mask)

        # Use last time point for predictions
        last = temporal_out[:, -1]

        return {
            "trend_logits": self.trend_head(last),
            "mrd_probability": self.mrd_head(last).squeeze(-1),
            "predicted_time_to_event": self.tte_head(last).squeeze(-1),
            "temporal_embeddings": temporal_out,
        }
