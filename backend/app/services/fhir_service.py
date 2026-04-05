# made by murari ambati
"""FHIR service — bridge to HAPI FHIR server."""

import httpx
from sqlalchemy.orm import Session

from backend.app.config import settings


class FHIRService:
    def __init__(self, db: Session):
        self.db = db
        self.base_url = settings.fhir_server_url

    def get_patient(self, fhir_id: str) -> dict:
        """Fetch a FHIR Patient resource."""
        resp = httpx.get(
            f"{self.base_url}/Patient/{fhir_id}",
            headers={"Accept": "application/fhir+json"},
            timeout=10,
        )
        resp.raise_for_status()
        return resp.json()

    def import_patient(self, fhir_id: str) -> dict:
        """Import FHIR Patient and related resources into ScreenRoute."""
        patient_data = self.get_patient(fhir_id)
        # TODO: map FHIR → internal schema, import observations, imaging studies
        return {"fhir_id": fhir_id, "status": "imported", "resource": patient_data}

    def export_patient(self, patient_id: str) -> dict:
        """Export ScreenRoute data as FHIR resources."""
        # TODO: map internal → FHIR Patient, CarePlan, RiskAssessment
        return {"patient_id": patient_id, "status": "exported", "resources": []}
