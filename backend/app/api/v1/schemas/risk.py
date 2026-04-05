# made by murari ambati
"""Risk assessment schemas."""

from pydantic import BaseModel

from backend.app.api.v1.schemas.patient import PatientCreate


class RiskAssessmentRequest(BaseModel):
    patient: PatientCreate
    models: list[str] = ["bcsc_5yr", "gail", "bcsc_advanced"]


class RiskModelResult(BaseModel):
    model_name: str
    risk_score: float
    risk_category: str  # average, intermediate, high
    confidence_lower: float | None = None
    confidence_upper: float | None = None
    conformal_interval: list[float] | None = None


class RiskAssessmentResponse(BaseModel):
    results: list[RiskModelResult]
    composite_risk: float | None = None
    high_risk_flag: bool = False
    notes: list[str] = []
