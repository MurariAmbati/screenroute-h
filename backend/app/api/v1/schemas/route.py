# made by murari ambati
"""Route comparison schemas."""

from pydantic import BaseModel

from backend.app.api.v1.schemas.patient import PatientCreate
from backend.app.api.v1.schemas.screening_state import ScreeningHistoryInput


class RouteComparisonRequest(BaseModel):
    patient: PatientCreate
    screening_history: ScreeningHistoryInput | None = None
    preferences: dict | None = None  # willing_mri, tolerance, etc.


class BenefitHarmProfile(BaseModel):
    detection_opportunity: float
    advanced_cancer_risk: float
    false_positive_rate: float
    benign_biopsy_rate: float
    exam_burden: float
    access_fit: float


class CandidateRoute(BaseModel):
    route_id: str
    name: str
    description: str
    guideline_family: str  # uspstf, acs_average, acs_high, nccn, screenroute
    interval_months: int
    modalities: list[str]
    benefit_harm: BenefitHarmProfile
    confidence_lower: BenefitHarmProfile | None = None
    confidence_upper: BenefitHarmProfile | None = None
    factors_driving_route: list[str]
    is_pareto_optimal: bool = False


class RouteComparisonResponse(BaseModel):
    patient_summary: dict
    candidate_routes: list[CandidateRoute]
    pareto_frontier: list[str]  # route_ids on the frontier
    guideline_disagreements: list[str]
    evidence_notes: list[str]
