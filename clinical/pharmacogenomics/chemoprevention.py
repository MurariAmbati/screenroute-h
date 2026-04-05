# made by murari ambati
"""Pharmacogenomics module for chemoprevention drug-gene interactions.

Models drug-gene interactions for breast cancer chemoprevention agents
(tamoxifen, raloxifene, exemestane, anastrozole) to personalize
preventive therapy recommendations.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class MetabolizerStatus(str, Enum):
    ULTRA_RAPID = "ultra_rapid"
    EXTENSIVE = "extensive"  # normal
    INTERMEDIATE = "intermediate"
    POOR = "poor"


class DrugClass(str, Enum):
    SERM = "serm"  # Selective Estrogen Receptor Modulator
    AI = "ai"  # Aromatase Inhibitor
    GNRH = "gnrh"  # GnRH Agonist


@dataclass
class Gene:
    symbol: str
    rsid: str | None = None
    alleles: tuple[str, str] = ("*1", "*1")
    phenotype: MetabolizerStatus = MetabolizerStatus.EXTENSIVE


@dataclass
class Drug:
    name: str
    drug_class: DrugClass
    relevant_genes: list[str]
    standard_dose_mg: float
    half_life_hours: float
    side_effects: list[str] = field(default_factory=list)


@dataclass
class DrugGeneInteraction:
    drug: Drug
    gene: Gene
    effect: str
    evidence_level: str  # "1A", "1B", "2A", "2B", "3", "4"
    recommendation: str
    dose_adjustment: float | None = None  # multiplier
    alternative_drug: str | None = None
    pmids: list[str] = field(default_factory=list)


# === Drug and gene definitions ===
CHEMOPREVENTION_DRUGS = {
    "tamoxifen": Drug(
        name="tamoxifen",
        drug_class=DrugClass.SERM,
        relevant_genes=["CYP2D6", "CYP3A4", "CYP2C9", "ABCB1"],
        standard_dose_mg=20.0,
        half_life_hours=168,
        side_effects=["hot_flashes", "thromboembolic", "endometrial_cancer", "cataracts"],
    ),
    "raloxifene": Drug(
        name="raloxifene",
        drug_class=DrugClass.SERM,
        relevant_genes=["UGT1A8", "UGT1A10"],
        standard_dose_mg=60.0,
        half_life_hours=32.5,
        side_effects=["hot_flashes", "leg_cramps", "thromboembolic"],
    ),
    "exemestane": Drug(
        name="exemestane",
        drug_class=DrugClass.AI,
        relevant_genes=["CYP3A4", "CYP19A1"],
        standard_dose_mg=25.0,
        half_life_hours=24,
        side_effects=["arthralgia", "osteoporosis", "hot_flashes"],
    ),
    "anastrozole": Drug(
        name="anastrozole",
        drug_class=DrugClass.AI,
        relevant_genes=["CYP3A4", "CYP19A1"],
        standard_dose_mg=1.0,
        half_life_hours=50,
        side_effects=["arthralgia", "osteoporosis", "hot_flashes", "cardiovascular"],
    ),
}

# CYP2D6 star allele activity scores
CYP2D6_ACTIVITY = {
    "*1": 1.0, "*2": 1.0, "*33": 1.0, "*35": 1.0,  # normal function
    "*9": 0.5, "*17": 0.5, "*29": 0.5, "*41": 0.5,  # decreased function
    "*3": 0.0, "*4": 0.0, "*5": 0.0, "*6": 0.0,     # no function
    "*1xN": 2.0, "*2xN": 2.0,                         # gene duplication
}


class PharmacokineticsEngine:
    """Model drug metabolism based on pharmacogenomic profile."""

    def compute_activity_score(self, gene: Gene) -> float:
        """Compute CYP2D6 activity score from diplotype."""
        if gene.symbol != "CYP2D6":
            return 1.0
        a1 = CYP2D6_ACTIVITY.get(gene.alleles[0], 1.0)
        a2 = CYP2D6_ACTIVITY.get(gene.alleles[1], 1.0)
        return a1 + a2

    def classify_metabolizer(self, gene: Gene) -> MetabolizerStatus:
        score = self.compute_activity_score(gene)
        if score >= 2.5:
            return MetabolizerStatus.ULTRA_RAPID
        elif score >= 1.25:
            return MetabolizerStatus.EXTENSIVE
        elif score > 0:
            return MetabolizerStatus.INTERMEDIATE
        return MetabolizerStatus.POOR

    def predict_endoxifen_level(
        self, cyp2d6: Gene, tamoxifen_dose_mg: float = 20.0
    ) -> dict[str, float]:
        """Predict endoxifen (active metabolite) plasma level."""
        activity_score = self.compute_activity_score(cyp2d6)
        # Normalized to standard: activity 2.0 at 20mg -> ~40 nM
        base_level = 40.0 * (tamoxifen_dose_mg / 20.0)
        predicted_level = base_level * (activity_score / 2.0)

        therapeutic_threshold = 5.97  # nM, Madlensky et al.
        return {
            "predicted_endoxifen_nM": predicted_level,
            "therapeutic_threshold_nM": therapeutic_threshold,
            "above_threshold": predicted_level >= therapeutic_threshold,
            "activity_score": activity_score,
        }


class ChemopreventionAdvisor:
    """Generate personalized chemoprevention recommendations.

    Integrates pharmacogenomic profile with breast cancer risk assessment
    to recommend optimal preventive therapy or alternatives.
    """

    def __init__(self):
        self.pk_engine = PharmacokineticsEngine()

    def evaluate_tamoxifen(
        self,
        cyp2d6: Gene,
        age: int,
        menopausal_status: str,
        vte_history: bool = False,
        risk_5year: float = 0.0,
    ) -> dict[str, Any]:
        """Evaluate tamoxifen suitability based on PGx and clinical factors."""
        metabolizer = self.pk_engine.classify_metabolizer(cyp2d6)
        endoxifen = self.pk_engine.predict_endoxifen_level(cyp2d6)

        result: dict[str, Any] = {
            "drug": "tamoxifen",
            "metabolizer_status": metabolizer.value,
            "endoxifen_prediction": endoxifen,
            "contraindications": [],
            "warnings": [],
            "recommendation": "",
            "alternatives": [],
            "evidence_level": "1A",
        }

        # Check contraindications
        if vte_history:
            result["contraindications"].append("History of VTE")

        # PGx-based recommendation
        if metabolizer == MetabolizerStatus.POOR:
            result["recommendation"] = (
                "AVOID tamoxifen — CYP2D6 poor metabolizer. "
                "Subtherapeutic endoxifen levels expected."
            )
            if menopausal_status == "postmenopausal":
                result["alternatives"] = ["exemestane", "anastrozole", "raloxifene"]
            else:
                result["alternatives"] = ["raloxifene"]
        elif metabolizer == MetabolizerStatus.INTERMEDIATE:
            result["recommendation"] = (
                "CAUTION with tamoxifen — CYP2D6 intermediate metabolizer. "
                "Consider dose increase to 40mg or alternative agent."
            )
            result["warnings"].append("Monitor endoxifen levels if available")
            result["alternatives"] = (
                ["exemestane", "anastrozole"] if menopausal_status == "postmenopausal"
                else ["raloxifene"]
            )
        elif metabolizer == MetabolizerStatus.ULTRA_RAPID:
            result["recommendation"] = (
                "Tamoxifen acceptable — CYP2D6 ultra-rapid metabolizer. "
                "Standard dose expected to produce adequate endoxifen levels. "
                "Monitor for increased side effects."
            )
        else:
            result["recommendation"] = (
                "Tamoxifen acceptable — CYP2D6 normal metabolizer. "
                "Standard 20mg dose recommended."
            )

        return result

    def recommend_chemoprevention(
        self,
        genes: dict[str, Gene],
        age: int,
        menopausal_status: str,
        risk_5year: float,
        risk_lifetime: float,
        comorbidities: set[str] | None = None,
    ) -> dict[str, Any]:
        """Generate comprehensive chemoprevention recommendation."""
        comorbidities = comorbidities or set()

        eligible = risk_5year >= 0.017 or risk_lifetime >= 0.20  # USPSTF threshold

        if not eligible:
            return {
                "eligible": False,
                "reason": f"5-year risk {risk_5year:.1%} below 1.7% threshold",
                "recommendation": "Chemoprevention not indicated. Continue risk-appropriate screening.",
            }

        recommendations: list[dict[str, Any]] = []

        # Evaluate tamoxifen
        cyp2d6 = genes.get("CYP2D6", Gene(symbol="CYP2D6"))
        tam_eval = self.evaluate_tamoxifen(
            cyp2d6, age, menopausal_status,
            vte_history="vte" in comorbidities,
            risk_5year=risk_5year,
        )
        recommendations.append(tam_eval)

        # Evaluate AIs for postmenopausal
        if menopausal_status == "postmenopausal":
            for drug_name in ["exemestane", "anastrozole"]:
                drug = CHEMOPREVENTION_DRUGS[drug_name]
                ai_result: dict[str, Any] = {
                    "drug": drug_name,
                    "recommendation": f"{drug_name.capitalize()} is an option for postmenopausal women.",
                    "contraindications": [],
                    "warnings": [],
                    "evidence_level": "1A",
                }
                if "osteoporosis" in comorbidities:
                    ai_result["warnings"].append(
                        "Caution: AIs may worsen osteoporosis. Monitor bone density."
                    )
                recommendations.append(ai_result)

        # Rank by suitability
        recommended_drugs = [
            r for r in recommendations
            if not r.get("contraindications") and "AVOID" not in r.get("recommendation", "")
        ]

        return {
            "eligible": True,
            "risk_5year": risk_5year,
            "risk_lifetime": risk_lifetime,
            "all_evaluations": recommendations,
            "top_recommendation": recommended_drugs[0] if recommended_drugs else None,
            "pharmacogenomic_summary": {
                gene_sym: {
                    "metabolizer": self.pk_engine.classify_metabolizer(gene).value,
                    "activity_score": self.pk_engine.compute_activity_score(gene),
                }
                for gene_sym, gene in genes.items()
            },
        }
