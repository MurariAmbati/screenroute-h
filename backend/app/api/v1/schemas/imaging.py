# made by murari ambati
"""Imaging schemas."""

from uuid import UUID

from pydantic import BaseModel


class ImagingStudyResponse(BaseModel):
    id: UUID
    study_instance_uid: str | None = None
    study_date: str | None = None
    modality: str | None = None
    laterality: str | None = None
    density_classification: str | None = None
    birads_prediction: str | None = None
    lesion_annotations: list[dict] | None = None

    model_config = {"from_attributes": True}


class AIAnalysisResult(BaseModel):
    study_id: UUID
    density: str
    density_confidence: float
    birads: int
    birads_confidence: float
    lesions: list[dict]
    roi_count: int
    embeddings_available: bool = False
