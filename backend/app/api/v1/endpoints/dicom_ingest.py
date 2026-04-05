# made by murari ambati
"""DICOM ingestion endpoints."""

from fastapi import APIRouter, Depends, UploadFile
from sqlalchemy.orm import Session

from backend.app.dependencies import get_db
from backend.app.services.dicom_service import DICOMService

router = APIRouter()


@router.post("/upload")
async def upload_dicom(file: UploadFile, patient_id: str, db: Session = Depends(get_db)):
    """Upload a DICOM file, de-identify, and store in Orthanc PACS."""
    service = DICOMService(db)
    return await service.ingest(file, patient_id)


@router.get("/studies/{patient_id}")
def list_dicom_studies(patient_id: str, db: Session = Depends(get_db)):
    """List DICOM studies for a patient from Orthanc."""
    service = DICOMService(db)
    return service.list_studies(patient_id)


@router.get("/viewer/{study_uid}")
def get_viewer_url(study_uid: str, db: Session = Depends(get_db)):
    """Get DICOMweb WADO-RS URL for the web viewer."""
    service = DICOMService(db)
    return service.get_viewer_metadata(study_uid)
