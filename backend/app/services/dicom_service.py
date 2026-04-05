# made by murari ambati
"""DICOM service — ingestion, de-identification, Orthanc integration."""

import httpx
from fastapi import UploadFile
from sqlalchemy.orm import Session

from backend.app.config import settings


class DICOMService:
    def __init__(self, db: Session):
        self.db = db
        self.orthanc_url = settings.orthanc_url

    async def ingest(self, file: UploadFile, patient_id: str) -> dict:
        """Receive DICOM, de-identify, and store in Orthanc."""
        content = await file.read()
        # TODO: de-identify using clinical.dicom.deidentifier
        # TODO: parse DICOM headers using clinical.dicom.parser

        # Upload to Orthanc
        resp = httpx.post(
            f"{self.orthanc_url}/instances",
            content=content,
            headers={"Content-Type": "application/dicom"},
            auth=(settings.orthanc_username, settings.orthanc_password),
            timeout=30,
        )
        resp.raise_for_status()

        return {
            "patient_id": patient_id,
            "orthanc_id": resp.json().get("ID"),
            "status": "ingested",
        }

    def list_studies(self, patient_id: str) -> list[dict]:
        """List DICOM studies from Orthanc for a patient."""
        # TODO: query Orthanc by patient identifier
        return []

    def get_viewer_metadata(self, study_uid: str) -> dict:
        """Get DICOMweb metadata for the web viewer."""
        return {
            "study_uid": study_uid,
            "wado_rs_url": f"{self.orthanc_url}/dicom-web/studies/{study_uid}",
        }
