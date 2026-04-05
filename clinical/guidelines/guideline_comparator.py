# made by murari ambati
"""Guideline comparator: compare learned policy against all guidelines."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .definitions import (
    ALL_GUIDELINES,
    ClinicalGuideline,
    ScreeningRecommendation,
    RiskCategory,
    ScreeningModality,
)


@dataclass
class GuidelineMatch:
    """How the learned policy compares to a specific guideline."""
    guideline_name: str
    concordance_rate: float           # Fraction of recommendations that agree
    more_aggressive: bool             # True if learned policy screens more
    differences: list[str]
    recommendation: ScreeningRecommendation | None


@dataclass
class PatientContext:
    """Patient context for guideline matching."""
    age: int
    lifetime_risk: float              # Percentage (e.g., 0.15 = 15%)
    risk_category: RiskCategory
    brca_carrier: bool = False
    chest_radiation_history: bool = False
    dense_breasts: bool = False
    family_history: bool = False


class GuidelineComparator:
    """Compare a learned screening policy against clinical guidelines."""

    def __init__(self, guidelines: dict[str, ClinicalGuideline] | None = None):
        self.guidelines = guidelines or ALL_GUIDELINES

    def get_recommendation(
        self,
        guideline_name: str,
        patient: PatientContext,
    ) -> ScreeningRecommendation | None:
        """Get the applicable recommendation for a patient from a guideline."""
        guideline = self.guidelines.get(guideline_name)
        if guideline is None:
            return None

        best_match: ScreeningRecommendation | None = None

        for rec in guideline.recommendations:
            # Check age range
            if patient.age < rec.start_age:
                continue
            if rec.end_age is not None and patient.age > rec.end_age:
                continue

            # Check risk category
            risk_match = self._risk_matches(patient.risk_category, rec.risk_category)
            if not risk_match:
                continue

            # Check conditions
            conditions_met = self._check_conditions(patient, rec.conditions)
            if not conditions_met and rec.conditions:
                continue

            # Prefer more specific (higher risk) recommendation
            if best_match is None or self._is_more_specific(rec, best_match):
                best_match = rec

        return best_match

    def compare_all(
        self,
        patient: PatientContext,
        learned_interval_months: int,
        learned_modality: ScreeningModality,
    ) -> list[GuidelineMatch]:
        """Compare learned policy against all guidelines for a patient."""
        results = []

        for name, guideline in self.guidelines.items():
            rec = self.get_recommendation(name, patient)
            differences = []

            if rec is None:
                results.append(GuidelineMatch(
                    guideline_name=name,
                    concordance_rate=0.0,
                    more_aggressive=False,
                    differences=["No applicable recommendation found"],
                    recommendation=None,
                ))
                continue

            concordant = True

            # Compare interval
            if learned_interval_months < rec.interval_months:
                differences.append(
                    f"Learned screens more frequently ({learned_interval_months}mo vs {rec.interval_months}mo)"
                )
                concordant = False
            elif learned_interval_months > rec.interval_months:
                differences.append(
                    f"Learned screens less frequently ({learned_interval_months}mo vs {rec.interval_months}mo)"
                )
                concordant = False

            # Compare modality
            if learned_modality != rec.modality:
                differences.append(
                    f"Different modality: learned={learned_modality.value}, guideline={rec.modality.value}"
                )
                concordant = False

            results.append(GuidelineMatch(
                guideline_name=name,
                concordance_rate=1.0 if concordant else 0.0,
                more_aggressive=learned_interval_months < rec.interval_months,
                differences=differences,
                recommendation=rec,
            ))

        return results

    @staticmethod
    def _risk_matches(patient_risk: RiskCategory, rec_risk: RiskCategory) -> bool:
        """Check if patient risk meets or exceeds the recommendation's risk level."""
        order = [RiskCategory.AVERAGE, RiskCategory.INTERMEDIATE, RiskCategory.HIGH, RiskCategory.VERY_HIGH]
        return order.index(patient_risk) >= order.index(rec_risk)

    @staticmethod
    def _is_more_specific(a: ScreeningRecommendation, b: ScreeningRecommendation) -> bool:
        order = [RiskCategory.AVERAGE, RiskCategory.INTERMEDIATE, RiskCategory.HIGH, RiskCategory.VERY_HIGH]
        return order.index(a.risk_category) > order.index(b.risk_category)

    @staticmethod
    def _check_conditions(patient: PatientContext, conditions: list[str]) -> bool:
        """Check if patient meets all conditions."""
        for cond in conditions:
            if cond == "brca_carrier" and not patient.brca_carrier:
                return False
            if cond == "lifetime_risk_gte_20pct" and patient.lifetime_risk < 0.20:
                return False
            if cond == "chest_radiation_history" and not patient.chest_radiation_history:
                return False
            if cond == "patient_preference":
                return True  # Always allow option-based recommendations
        return True
