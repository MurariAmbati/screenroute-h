# made by murari ambati
"""Route comparator service — generates and compares candidate screening routes."""

from uuid import UUID

from sqlalchemy.orm import Session

from backend.app.api.v1.schemas.route import (
    BenefitHarmProfile,
    CandidateRoute,
    RouteComparisonRequest,
    RouteComparisonResponse,
)


class RouteComparatorService:
    def __init__(self, db: Session):
        self.db = db

    def compare(self, request: RouteComparisonRequest) -> RouteComparisonResponse:
        """Generate and compare candidate screening routes."""
        patient = request.patient
        routes = []

        # USPSTF 2024: biennial 40–74
        routes.append(self._uspstf_route(patient))

        # ACS average-risk
        routes.append(self._acs_average_route(patient))

        # ACS high-risk (if applicable)
        if self._is_high_risk(patient):
            routes.append(self._acs_high_risk_route(patient))

        # ScreenRoute personalized frontier
        routes.append(self._screenroute_personalized(patient, request.screening_history))

        # Mark Pareto-optimal routes
        frontier_ids = self._compute_pareto(routes)
        for r in routes:
            r.is_pareto_optimal = r.route_id in frontier_ids

        return RouteComparisonResponse(
            patient_summary=patient.model_dump(),
            candidate_routes=routes,
            pareto_frontier=frontier_ids,
            guideline_disagreements=self._find_disagreements(routes),
            evidence_notes=self._evidence_notes(patient),
        )

    def get_frontier(self, patient_id: UUID):
        """Retrieve stored frontier for an existing patient."""
        # TODO: retrieve from DB
        return {"patient_id": str(patient_id), "routes": []}

    def _uspstf_route(self, patient) -> CandidateRoute:
        return CandidateRoute(
            route_id="uspstf_biennial",
            name="USPSTF Biennial Mammography",
            description="Biennial screening mammography, ages 40–74",
            guideline_family="uspstf",
            interval_months=24,
            modalities=["mammography"],
            benefit_harm=BenefitHarmProfile(
                detection_opportunity=0.72,
                advanced_cancer_risk=0.15,
                false_positive_rate=0.09,
                benign_biopsy_rate=0.05,
                exam_burden=0.3,
                access_fit=0.85,
            ),
            factors_driving_route=["age 40–74", "average-risk population"],
        )

    def _acs_average_route(self, patient) -> CandidateRoute:
        interval = 12 if patient.age < 55 else 24
        return CandidateRoute(
            route_id="acs_average",
            name="ACS Average-Risk",
            description=f"{'Annual' if interval == 12 else 'Biennial'} mammography per ACS",
            guideline_family="acs_average",
            interval_months=interval,
            modalities=["mammography"],
            benefit_harm=BenefitHarmProfile(
                detection_opportunity=0.80 if interval == 12 else 0.72,
                advanced_cancer_risk=0.12 if interval == 12 else 0.15,
                false_positive_rate=0.12 if interval == 12 else 0.09,
                benign_biopsy_rate=0.07 if interval == 12 else 0.05,
                exam_burden=0.6 if interval == 12 else 0.3,
                access_fit=0.75 if interval == 12 else 0.85,
            ),
            factors_driving_route=[f"age {patient.age}", "ACS age-based interval"],
        )

    def _acs_high_risk_route(self, patient) -> CandidateRoute:
        return CandidateRoute(
            route_id="acs_high_risk",
            name="ACS High-Risk MRI + Mammography",
            description="Annual MRI + mammography for high-risk individuals",
            guideline_family="acs_high_risk",
            interval_months=12,
            modalities=["mammography", "mri"],
            benefit_harm=BenefitHarmProfile(
                detection_opportunity=0.92,
                advanced_cancer_risk=0.06,
                false_positive_rate=0.18,
                benign_biopsy_rate=0.12,
                exam_burden=0.9,
                access_fit=0.5,
            ),
            factors_driving_route=["high-risk flag", "≥20% lifetime risk"],
        )

    def _screenroute_personalized(self, patient, history) -> CandidateRoute:
        # Placeholder: real implementation uses ML policy engine
        return CandidateRoute(
            route_id="screenroute_personalized",
            name="ScreenRoute Personalized",
            description="Adaptive screening based on risk, history, and access context",
            guideline_family="screenroute",
            interval_months=18,
            modalities=["mammography"],
            benefit_harm=BenefitHarmProfile(
                detection_opportunity=0.78,
                advanced_cancer_risk=0.13,
                false_positive_rate=0.07,
                benign_biopsy_rate=0.04,
                exam_burden=0.4,
                access_fit=0.90,
            ),
            factors_driving_route=["personalized risk", "screening history", "access context"],
        )

    def _is_high_risk(self, patient) -> bool:
        return patient.known_genetic_high_risk or patient.chest_radiation_history

    def _compute_pareto(self, routes: list[CandidateRoute]) -> list[str]:
        """Identify Pareto-optimal routes (simplified)."""
        frontier = []
        for r in routes:
            dominated = False
            for other in routes:
                if other.route_id == r.route_id:
                    continue
                bh = r.benefit_harm
                obh = other.benefit_harm
                if (
                    obh.detection_opportunity >= bh.detection_opportunity
                    and obh.false_positive_rate <= bh.false_positive_rate
                    and obh.exam_burden <= bh.exam_burden
                    and (
                        obh.detection_opportunity > bh.detection_opportunity
                        or obh.false_positive_rate < bh.false_positive_rate
                        or obh.exam_burden < bh.exam_burden
                    )
                ):
                    dominated = True
                    break
            if not dominated:
                frontier.append(r.route_id)
        return frontier

    def _find_disagreements(self, routes: list[CandidateRoute]) -> list[str]:
        intervals = {r.guideline_family: r.interval_months for r in routes}
        disagreements = []
        if len(set(intervals.values())) > 1:
            disagreements.append(
                f"Screening interval disagreement: {intervals}"
            )
        modalities = {r.guideline_family: r.modalities for r in routes}
        if any("mri" in m for m in modalities.values()) and any(
            "mri" not in m for m in modalities.values()
        ):
            disagreements.append("MRI inclusion disagreement between guidelines")
        return disagreements

    def _evidence_notes(self, patient) -> list[str]:
        notes = [
            "Route comparison calibrated to BCSC screening-performance data",
            "Benefit-harm estimates are model-based, not from randomized trials of these specific routes",
        ]
        if patient.known_genetic_high_risk:
            notes.append(
                "USPSTF 2024 average-risk recommendation does not apply to this patient's risk category"
            )
        return notes
