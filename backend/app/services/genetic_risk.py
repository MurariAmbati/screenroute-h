# made by murari ambati
"""
Polygenic Risk Score (PRS) integration service.

Integrates genetic data — BRCA1/2 mutations, polygenic risk scores,
and pharmacogenomic variants — into the risk assessment pipeline.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any

import numpy as np


class GeneticTestType(str, Enum):
    BRCA_PANEL = "brca_panel"
    MULTI_GENE_PANEL = "multi_gene_panel"
    POLYGENIC_RISK_SCORE = "polygenic_risk_score"
    WHOLE_EXOME = "whole_exome"
    WHOLE_GENOME = "whole_genome"
    PHARMACOGENOMIC = "pharmacogenomic"


class MutationSignificance(str, Enum):
    PATHOGENIC = "pathogenic"
    LIKELY_PATHOGENIC = "likely_pathogenic"
    VUS = "variant_of_uncertain_significance"
    LIKELY_BENIGN = "likely_benign"
    BENIGN = "benign"


@dataclass
class GeneticVariant:
    gene: str
    variant: str
    zygosity: str
    significance: MutationSignificance
    allele_frequency: float = 0.0
    odds_ratio: float = 1.0
    source: str = ""


@dataclass
class PolygenicRiskScore:
    score: float
    percentile: float
    n_variants: int
    reference_population: str
    confidence_interval: tuple[float, float] = (0.0, 0.0)

    @property
    def relative_risk(self) -> float:
        return np.exp(self.score)

    @property
    def risk_category(self) -> str:
        if self.percentile >= 95:
            return "very_high"
        if self.percentile >= 80:
            return "high"
        if self.percentile >= 50:
            return "average"
        if self.percentile >= 20:
            return "below_average"
        return "low"


@dataclass
class GeneticProfile:
    patient_id: str
    test_type: GeneticTestType
    variants: list[GeneticVariant]
    prs: PolygenicRiskScore | None = None
    brca1_status: str = "not_tested"
    brca2_status: str = "not_tested"
    atm_status: str = "not_tested"
    chek2_status: str = "not_tested"
    palb2_status: str = "not_tested"
    tp53_status: str = "not_tested"

    @property
    def has_high_penetrance_mutation(self) -> bool:
        high_pen_genes = {"BRCA1", "BRCA2", "TP53", "PTEN", "CDH1"}
        return any(
            v.gene in high_pen_genes
            and v.significance
            in (MutationSignificance.PATHOGENIC, MutationSignificance.LIKELY_PATHOGENIC)
            for v in self.variants
        )

    @property
    def has_moderate_penetrance_mutation(self) -> bool:
        mod_pen_genes = {"ATM", "CHEK2", "PALB2", "BARD1", "RAD51C", "RAD51D"}
        return any(
            v.gene in mod_pen_genes
            and v.significance
            in (MutationSignificance.PATHOGENIC, MutationSignificance.LIKELY_PATHOGENIC)
            for v in self.variants
        )


SCREENING_ADJUSTMENT = {
    "BRCA1": {"start_age": 25, "interval_months": 6, "add_mri": True, "lifetime_risk_multiplier": 8.0},
    "BRCA2": {"start_age": 25, "interval_months": 6, "add_mri": True, "lifetime_risk_multiplier": 5.0},
    "TP53": {"start_age": 20, "interval_months": 12, "add_mri": True, "lifetime_risk_multiplier": 10.0},
    "ATM": {"start_age": 40, "interval_months": 12, "add_mri": True, "lifetime_risk_multiplier": 2.5},
    "CHEK2": {"start_age": 40, "interval_months": 12, "add_mri": False, "lifetime_risk_multiplier": 2.0},
    "PALB2": {"start_age": 30, "interval_months": 12, "add_mri": True, "lifetime_risk_multiplier": 3.5},
}


class GeneticRiskService:
    """Integrate genetic data into screening policy optimization."""

    def __init__(self):
        self._profiles: dict[str, GeneticProfile] = {}

    async def process_genetic_test(
        self,
        patient_id: str,
        test_type: GeneticTestType,
        results: dict[str, Any],
    ) -> GeneticProfile:
        variants = []
        for gene, variant_data in results.get("variants", {}).items():
            variants.append(
                GeneticVariant(
                    gene=gene,
                    variant=variant_data.get("variant", ""),
                    zygosity=variant_data.get("zygosity", "heterozygous"),
                    significance=MutationSignificance(
                        variant_data.get("significance", "benign")
                    ),
                    odds_ratio=variant_data.get("odds_ratio", 1.0),
                )
            )

        prs = None
        if "prs" in results:
            prs_data = results["prs"]
            prs = PolygenicRiskScore(
                score=prs_data["score"],
                percentile=prs_data["percentile"],
                n_variants=prs_data.get("n_variants", 0),
                reference_population=prs_data.get("reference", "EUR"),
            )

        profile = GeneticProfile(
            patient_id=patient_id,
            test_type=test_type,
            variants=variants,
            prs=prs,
        )
        self._profiles[patient_id] = profile
        return profile

    def compute_genetic_risk_modifier(self, profile: GeneticProfile) -> dict:
        """Compute risk modifications from genetic data."""
        risk_multiplier = 1.0
        screening_mods = {
            "start_age_adjustment": 0,
            "interval_months": 12,
            "add_mri": False,
            "add_ultrasound": False,
        }

        # High-penetrance mutations
        for variant in profile.variants:
            if variant.significance not in (
                MutationSignificance.PATHOGENIC,
                MutationSignificance.LIKELY_PATHOGENIC,
            ):
                continue

            if variant.gene in SCREENING_ADJUSTMENT:
                adj = SCREENING_ADJUSTMENT[variant.gene]
                risk_multiplier = max(risk_multiplier, adj["lifetime_risk_multiplier"])
                screening_mods["start_age_adjustment"] = min(
                    screening_mods["start_age_adjustment"],
                    adj["start_age"] - 50,
                )
                screening_mods["interval_months"] = min(
                    screening_mods["interval_months"],
                    adj["interval_months"],
                )
                screening_mods["add_mri"] = screening_mods["add_mri"] or adj["add_mri"]

        # Polygenic risk score contribution
        if profile.prs:
            prs_multiplier = profile.prs.relative_risk
            risk_multiplier *= prs_multiplier

        return {
            "genetic_risk_multiplier": round(risk_multiplier, 3),
            "screening_modifications": screening_mods,
            "has_high_penetrance": profile.has_high_penetrance_mutation,
            "has_moderate_penetrance": profile.has_moderate_penetrance_mutation,
            "prs_percentile": profile.prs.percentile if profile.prs else None,
            "prs_category": profile.prs.risk_category if profile.prs else None,
        }
