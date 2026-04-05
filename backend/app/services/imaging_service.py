# made by murari ambati
"""Imaging service — AI analysis orchestration."""

from uuid import UUID

from sqlalchemy.orm import Session

from backend.app.db.models.imaging_study import ImagingStudy


class ImagingService:
    def __init__(self, db: Session):
        self.db = db

    def list_studies(self, patient_id: UUID) -> list[dict]:
        studies = (
            self.db.query(ImagingStudy)
            .filter(ImagingStudy.patient_id == patient_id)
            .all()
        )
        return [
            {
                "id": str(s.id),
                "study_date": str(s.study_date) if s.study_date else None,
                "modality": s.modality,
                "density": s.density_classification,
                "birads": s.birads_prediction,
            }
            for s in studies
        ]

    def get_analysis(self, study_id: UUID) -> dict:
        study = self.db.query(ImagingStudy).filter(ImagingStudy.id == study_id).first()
        if not study:
            return {"error": "Study not found"}
        return {
            "study_id": str(study.id),
            "density": study.density_classification,
            "birads": study.birads_prediction,
            "lesions": study.lesion_annotations or [],
        }

    def analyze(self, study_id: UUID) -> dict:
        """Trigger AI analysis pipeline for a study."""
        # TODO: dispatch to ML worker
        return {"study_id": str(study_id), "status": "analysis_queued"}
