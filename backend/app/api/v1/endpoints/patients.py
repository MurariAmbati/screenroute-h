# made by murari ambati
"""Patient management endpoints."""

from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.app.api.v1.schemas.patient import PatientCreate, PatientResponse
from backend.app.dependencies import get_db
from backend.app.services.patient_service import PatientService

router = APIRouter()


@router.post("/", response_model=PatientResponse, status_code=201)
def create_patient(patient: PatientCreate, db: Session = Depends(get_db)):
    """Create a new patient profile for screening simulation."""
    service = PatientService(db)
    return service.create(patient)


@router.get("/{patient_id}", response_model=PatientResponse)
def get_patient(patient_id: UUID, db: Session = Depends(get_db)):
    """Retrieve a patient profile by ID."""
    service = PatientService(db)
    return service.get(patient_id)


@router.get("/", response_model=list[PatientResponse])
def list_patients(skip: int = 0, limit: int = 50, db: Session = Depends(get_db)):
    """List patient profiles."""
    service = PatientService(db)
    return service.list(skip=skip, limit=limit)


@router.delete("/{patient_id}", status_code=204)
def delete_patient(patient_id: UUID, db: Session = Depends(get_db)):
    """Delete a patient profile."""
    service = PatientService(db)
    service.delete(patient_id)
