# made by murari ambati
"""FHIR gateway endpoints — bridge to HAPI FHIR server."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.app.dependencies import get_db
from backend.app.services.fhir_service import FHIRService

router = APIRouter()


@router.get("/patient/{fhir_id}")
def get_fhir_patient(fhir_id: str, db: Session = Depends(get_db)):
    """Fetch a FHIR Patient and map to ScreenRoute schema."""
    service = FHIRService(db)
    return service.get_patient(fhir_id)


@router.post("/import/{fhir_id}")
def import_fhir_patient(fhir_id: str, db: Session = Depends(get_db)):
    """Import a FHIR Patient with screening history into ScreenRoute."""
    service = FHIRService(db)
    return service.import_patient(fhir_id)


@router.post("/export/{patient_id}")
def export_to_fhir(patient_id: str, db: Session = Depends(get_db)):
    """Export a ScreenRoute patient and screening plan as FHIR resources."""
    service = FHIRService(db)
    return service.export_patient(patient_id)
