# made by murari ambati
"""Risk stratification engine using clinical guidelines."""

from __future__ import annotations

from dataclasses import dataclass
from .definitions import RiskCategory


@dataclass
class RiskStratificationResult:
    """Result of risk stratification assessment."""
    category: RiskCategory
    lifetime_risk: float
    five_year_risk: float
    factors: list[str]
    recommended_supplemental: list[str]


class RiskStratifier:
    """Categorize patients into risk tiers based on clinical criteria.

    Uses the standard clinical risk thresholds:
    - Average: Lifetime risk < 15%
    - Intermediate: 15-20% lifetime risk
    - High: ≥ 20% lifetime risk
    - Very High: Known BRCA/high-penetrance mutation or prior chest radiation
    """

    THRESHOLDS = {
        RiskCategory.AVERAGE: (0.0, 0.15),
        RiskCategory.INTERMEDIATE: (0.15, 0.20),
        RiskCategory.HIGH: (0.20, 1.0),
    }

    def stratify(
        self,
        lifetime_risk: float,
        five_year_risk: float = 0.0,
        brca_carrier: bool = False,
        prior_chest_radiation: bool = False,
        li_fraumeni: bool = False,
    ) -> RiskStratificationResult:
        """Stratify a patient into a risk category."""
        factors = []

        # Very High: genetic predisposition
        if brca_carrier or li_fraumeni:
            category = RiskCategory.VERY_HIGH
            if brca_carrier:
                factors.append("BRCA1/2 carrier")
            if li_fraumeni:
                factors.append("Li-Fraumeni syndrome")
        elif prior_chest_radiation:
            category = RiskCategory.VERY_HIGH
            factors.append("Prior chest radiation age 10-30")
        elif lifetime_risk >= 0.20:
            category = RiskCategory.HIGH
            factors.append(f"Lifetime risk ≥20% ({lifetime_risk:.1%})")
        elif lifetime_risk >= 0.15:
            category = RiskCategory.INTERMEDIATE
            factors.append(f"Lifetime risk 15-20% ({lifetime_risk:.1%})")
        else:
            category = RiskCategory.AVERAGE
            factors.append(f"Average risk ({lifetime_risk:.1%})")

        # Supplemental screening recommendations
        supplemental = []
        if category in (RiskCategory.HIGH, RiskCategory.VERY_HIGH):
            supplemental.append("breast_mri")
        if category == RiskCategory.INTERMEDIATE:
            supplemental.append("consider_breast_mri")

        return RiskStratificationResult(
            category=category,
            lifetime_risk=lifetime_risk,
            five_year_risk=five_year_risk,
            factors=factors,
            recommended_supplemental=supplemental,
        )
