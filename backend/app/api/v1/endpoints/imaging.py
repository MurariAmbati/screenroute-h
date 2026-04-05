# made by murari ambati
"""Imaging endpoints — AI analysis, feature extraction."""

from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.app.dependencies import get_db
from backend.app.services.imaging_service import ImagingService

router = APIRouter()


@router.get("/{patient_id}/studies")
def list_studies(patient_id: UUID, db: Session = Depends(get_db)):
    """List imaging studies for a patient."""
    service = ImagingService(db)
    return service.list_studies(patient_id)


@router.get("/study/{study_id}/analysis")
def get_analysis(study_id: UUID, db: Session = Depends(get_db)):
    """Get AI analysis results for an imaging study."""
    service = ImagingService(db)
    return service.get_analysis(study_id)


@router.post("/study/{study_id}/analyze")
def run_analysis(study_id: UUID, db: Session = Depends(get_db)):
    """Trigger AI analysis (density, BI-RADS, lesion detection) for a study."""
    service = ImagingService(db)
    return service.analyze(study_id)
