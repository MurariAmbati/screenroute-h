# made by murari ambati
"""Risk assessment endpoints."""

from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.app.api.v1.schemas.risk import RiskAssessmentRequest, RiskAssessmentResponse
from backend.app.dependencies import get_db
from backend.app.services.risk_engine import RiskEngineService

router = APIRouter()


@router.post("/assess", response_model=RiskAssessmentResponse)
def assess_risk(request: RiskAssessmentRequest, db: Session = Depends(get_db)):
    """Compute baseline risk estimates (BCSC, Gail, advanced-risk) for a patient."""
    service = RiskEngineService(db)
    return service.assess(request)


@router.get("/{patient_id}/history", response_model=list[RiskAssessmentResponse])
def risk_history(patient_id: UUID, db: Session = Depends(get_db)):
    """Get historical risk assessments for a patient."""
    service = RiskEngineService(db)
    return service.get_history(patient_id)
