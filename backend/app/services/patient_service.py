# made by murari ambati
"""Patient CRUD service."""

from uuid import UUID

from sqlalchemy.orm import Session

from backend.app.api.v1.schemas.patient import PatientCreate
from backend.app.core.exceptions import PatientNotFoundError
from backend.app.db.models.patient import Patient


class PatientService:
    def __init__(self, db: Session):
        self.db = db

    def create(self, data: PatientCreate) -> Patient:
        patient = Patient(**data.model_dump())
        self.db.add(patient)
        self.db.commit()
        self.db.refresh(patient)
        return patient

    def get(self, patient_id: UUID) -> Patient:
        patient = self.db.query(Patient).filter(Patient.id == patient_id).first()
        if not patient:
            raise PatientNotFoundError(str(patient_id))
        return patient

    def list(self, skip: int = 0, limit: int = 50) -> list[Patient]:
        return self.db.query(Patient).offset(skip).limit(limit).all()

    def delete(self, patient_id: UUID) -> None:
        patient = self.get(patient_id)
        self.db.delete(patient)
        self.db.commit()
