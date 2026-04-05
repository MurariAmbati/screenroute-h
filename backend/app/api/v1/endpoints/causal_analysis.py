# made by murari ambati
"""Causal analysis endpoints."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.app.api.v1.schemas.causal import InterventionRequest, CausalEffectResponse
from backend.app.dependencies import get_db
from backend.app.services.causal_service import CausalService

router = APIRouter()


@router.get("/dag")
def get_dag(db: Session = Depends(get_db)):
    """Get the screening causal DAG structure for visualization."""
    service = CausalService(db)
    return service.get_dag()


@router.post("/intervene", response_model=CausalEffectResponse)
def intervene(request: InterventionRequest, db: Session = Depends(get_db)):
    """Apply a do-calculus intervention and estimate causal effects."""
    service = CausalService(db)
    return service.intervene(request)


@router.get("/effects/{patient_id}")
def patient_effects(patient_id: str, db: Session = Depends(get_db)):
    """Get estimated individual treatment effects for a patient."""
    service = CausalService(db)
    return service.patient_effects(patient_id)
