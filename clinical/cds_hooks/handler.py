# made by murari ambati
"""CDS Hooks request handler: processes hook requests and returns cards."""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta
from typing import Any

from .service import (
    CDSCard, CDSLink, CDSSuggestion,
    CardIndicator, HookType,
)
from ..guidelines.guideline_comparator import GuidelineComparator, PatientContext
from ..guidelines.definitions import RiskCategory, ScreeningModality


class CDSHookHandler:
    """Processes CDS Hooks requests and generates response cards."""

    def __init__(self):
        self.comparator = GuidelineComparator()

    def handle_patient_view(
        self,
        patient_data: dict[str, Any],
        prefetch_data: dict[str, Any],
    ) -> list[CDSCard]:
        """Handle patient-view hook: show screening status and recommendations."""
        cards: list[CDSCard] = []

        # Extract patient context
        age = patient_data.get("age", 0)
        if age < 25 or patient_data.get("gender") != "female":
            return cards

        # Determine screening status from prefetch
        last_screening_date = self._extract_last_screening_date(prefetch_data)
        risk_data = self._extract_risk_assessment(prefetch_data)

        context = PatientContext(
            age=age,
            lifetime_risk=risk_data.get("lifetime_risk", 0.12),
            risk_category=self._determine_risk_category(risk_data),
            brca_carrier=risk_data.get("brca_carrier", False),
            dense_breasts=risk_data.get("dense_breasts", False),
        )

        # Check if screening is due
        if self._is_screening_due(last_screening_date, context):
            cards.append(self._build_screening_due_card(context, last_screening_date))

        # Risk assessment card
        if risk_data.get("lifetime_risk", 0) >= 0.15:
            cards.append(self._build_high_risk_card(context, risk_data))

        return cards

    def handle_order_select(
        self,
        patient_data: dict[str, Any],
        selected_orders: list[dict[str, Any]],
        prefetch_data: dict[str, Any],
    ) -> list[CDSCard]:
        """Handle order-select hook: suggest optimal screening modality."""
        cards: list[CDSCard] = []

        # Check if any selected order is a screening order
        for order in selected_orders:
            code = order.get("code", {}).get("coding", [{}])[0].get("code", "")
            if code in ("24606-6", "MG"):  # Mammography LOINC
                risk_data = self._extract_risk_assessment(prefetch_data)
                lifetime_risk = risk_data.get("lifetime_risk", 0.12)

                if lifetime_risk >= 0.20:
                    cards.append(CDSCard(
                        uuid=str(uuid.uuid4()),
                        summary="Consider adding breast MRI",
                        detail=(
                            f"Patient's lifetime risk is {lifetime_risk:.0%}, which exceeds the 20% "
                            "threshold for supplemental MRI screening per ACR/NCCN guidelines."
                        ),
                        indicator=CardIndicator.WARNING,
                        suggestions=[CDSSuggestion(
                            label="Add breast MRI order",
                            isRecommended=True,
                        )],
                        links=[CDSLink(
                            label="Open ScreenRoute",
                            url="/launch?patient={{context.patientId}}",
                            type="smart",
                        )],
                    ))

        return cards

    def _build_screening_due_card(
        self,
        context: PatientContext,
        last_date: datetime | None,
    ) -> CDSCard:
        days_since = (datetime.now() - last_date).days if last_date else None
        detail = "No prior screening records found." if last_date is None else (
            f"Last mammogram was {days_since} days ago."
        )

        return CDSCard(
            uuid=str(uuid.uuid4()),
            summary=f"Breast cancer screening is due (risk: {context.risk_category.value})",
            detail=detail + " Personalized screening recommendation available in ScreenRoute.",
            indicator=CardIndicator.WARNING,
            suggestions=[CDSSuggestion(
                label="Order screening mammogram",
                isRecommended=True,
            )],
            links=[CDSLink(
                label="View personalized plan in ScreenRoute",
                url="/launch?patient={{context.patientId}}",
                type="smart",
            )],
        )

    def _build_high_risk_card(
        self,
        context: PatientContext,
        risk_data: dict[str, Any],
    ) -> CDSCard:
        return CDSCard(
            uuid=str(uuid.uuid4()),
            summary=f"Elevated breast cancer risk: {context.lifetime_risk:.0%} lifetime",
            detail=(
                f"This patient has a {context.risk_category.value} risk profile. "
                "Consider enhanced screening with supplemental modalities."
            ),
            indicator=CardIndicator.INFO,
            links=[CDSLink(
                label="View risk details in ScreenRoute",
                url="/launch?patient={{context.patientId}}&tab=risk",
                type="smart",
            )],
        )

    @staticmethod
    def _is_screening_due(last_date: datetime | None, context: PatientContext) -> bool:
        if last_date is None:
            return context.age >= 40
        months_since = (datetime.now() - last_date).days / 30.44
        threshold = 12 if context.risk_category in (RiskCategory.HIGH, RiskCategory.VERY_HIGH) else 24
        return months_since >= threshold

    @staticmethod
    def _extract_last_screening_date(prefetch: dict[str, Any]) -> datetime | None:
        reports = prefetch.get("diagnosticReports", {}).get("entry", [])
        if reports:
            date_str = reports[0].get("resource", {}).get("effectiveDateTime")
            if date_str:
                try:
                    return datetime.fromisoformat(date_str.replace("Z", "+00:00"))
                except ValueError:
                    pass
        return None

    @staticmethod
    def _extract_risk_assessment(prefetch: dict[str, Any]) -> dict[str, Any]:
        assessments = prefetch.get("riskAssessments", {}).get("entry", [])
        if assessments:
            resource = assessments[0].get("resource", {})
            predictions = resource.get("prediction", [])
            result: dict[str, Any] = {}
            for pred in predictions:
                prob = pred.get("probabilityDecimal")
                rationale = pred.get("rationale", "").lower()
                if prob is not None:
                    if "lifetime" in rationale:
                        result["lifetime_risk"] = prob
                    elif "5-year" in rationale or "5y" in rationale:
                        result["five_year_risk"] = prob
            return result
        return {}

    @staticmethod
    def _determine_risk_category(risk_data: dict[str, Any]) -> RiskCategory:
        lifetime = risk_data.get("lifetime_risk", 0.12)
        if risk_data.get("brca_carrier"):
            return RiskCategory.VERY_HIGH
        if lifetime >= 0.20:
            return RiskCategory.HIGH
        if lifetime >= 0.15:
            return RiskCategory.INTERMEDIATE
        return RiskCategory.AVERAGE
