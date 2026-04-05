# made by murari ambati
"""Risk engine service — computes baseline risk using BCSC, Gail, advanced-risk models."""

from sqlalchemy.orm import Session

from backend.app.api.v1.schemas.risk import RiskAssessmentRequest, RiskAssessmentResponse, RiskModelResult


class RiskEngineService:
    def __init__(self, db: Session):
        self.db = db

    def assess(self, request: RiskAssessmentRequest) -> RiskAssessmentResponse:
        """Compute risk estimates from requested models."""
        results = []
        patient = request.patient

        for model_name in request.models:
            if model_name == "bcsc_5yr":
                results.append(self._bcsc_5yr(patient))
            elif model_name == "gail":
                results.append(self._gail(patient))
            elif model_name == "bcsc_advanced":
                results.append(self._bcsc_advanced(patient))

        high_risk = any(r.risk_category == "high" for r in results)
        composite = max((r.risk_score for r in results), default=0.0)

        return RiskAssessmentResponse(
            results=results,
            composite_risk=composite,
            high_risk_flag=high_risk,
            notes=self._generate_notes(patient, results),
        )

    def get_history(self, patient_id):
        """Get historical risk assessments."""
        # TODO: query from DB
        return []

    def _bcsc_5yr(self, patient) -> RiskModelResult:
        """BCSC 5-year invasive breast cancer risk approximation."""
        # Simplified placeholder — real implementation uses BCSC coefficients
        base_risk = 0.01 * (patient.age / 50)
        if patient.family_history_first_degree:
            base_risk *= 1.7
        if patient.num_prior_biopsies > 0:
            base_risk *= 1.5

        category = "average"
        if base_risk > 0.03:
            category = "intermediate"
        if base_risk > 0.05:
            category = "high"

        return RiskModelResult(
            model_name="bcsc_5yr",
            risk_score=round(base_risk, 4),
            risk_category=category,
        )

    def _gail(self, patient) -> RiskModelResult:
        """Gail/BCRAT model approximation."""
        base_risk = 0.008 * (patient.age / 50)
        if patient.family_history_first_degree:
            base_risk *= 2.0
        if patient.age_at_menarche and patient.age_at_menarche < 12:
            base_risk *= 1.2

        category = "average"
        if base_risk > 0.017:
            category = "intermediate"
        if base_risk > 0.05:
            category = "high"

        return RiskModelResult(
            model_name="gail",
            risk_score=round(base_risk, 4),
            risk_category=category,
        )

    def _bcsc_advanced(self, patient) -> RiskModelResult:
        """BCSC 6-year advanced breast cancer risk approximation."""
        base_risk = 0.005 * (patient.age / 50)
        if patient.family_history_first_degree:
            base_risk *= 1.5

        category = "average"
        if base_risk > 0.02:
            category = "intermediate"

        return RiskModelResult(
            model_name="bcsc_advanced",
            risk_score=round(base_risk, 4),
            risk_category=category,
        )

    def _generate_notes(self, patient, results) -> list[str]:
        notes = []
        if patient.known_genetic_high_risk:
            notes.append(
                "Patient flagged as known genetic high-risk. "
                "Standard average-risk models may underestimate true risk."
            )
        if patient.chest_radiation_history:
            notes.append(
                "History of chest radiation. Consider enhanced screening per ACS/NCCN guidelines."
            )
        return notes
